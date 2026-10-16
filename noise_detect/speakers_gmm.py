"""Identification des voix par MFCC + GMM , en numpy pur.

Aucune dépendance à torch ni scikit-learn : fonctionne sur les PC où Windows bloque
ces bibliothèques. Mêmes méthodes que SpeakerID (speakers.py) : enroll, scores, identify.
Une voix est acceptée si son meilleur profil dépasse la moyenne des autres d'au moins
GMM_ACCEPT_OFFSET (à régler avec test_identification.py)."""
import os

import numpy as np

from . import config as C
from . import dsp

PROFILE_DIR = os.path.join(os.path.dirname(__file__), "..", "profiles")


def _logsumexp(a, axis=1):
    m = a.max(axis=axis, keepdims=True)
    return (m + np.log(np.exp(a - m).sum(axis=axis, keepdims=True))).squeeze(axis)


class DiagGMM:
    """Mélange de gaussiennes à covariance diagonale (algorithme EM)."""

    def __init__(self, k=8, iters=100, reg=1e-3, seed=0):
        self.k, self.iters, self.reg, self.seed = k, iters, reg, seed
        self.w = self.means = self.var = None

    def _comp_logprob(self, X):
        inv = 1.0 / self.var                                         # (k, d)
        quad = (X ** 2) @ inv.T - 2 * X @ (self.means * inv).T + (self.means ** 2 * inv).sum(1)
        const = X.shape[1] * np.log(2 * np.pi) + np.log(self.var).sum(1)
        return -0.5 * (quad + const)                                 # (n, k)

    def fit(self, X):
        X = np.asarray(X, dtype=np.float64)
        n, d = X.shape
        k = min(self.k, n)
        rng = np.random.default_rng(self.seed)
        means = X[rng.choice(n, k, replace=False)].copy()
        for _ in range(10):                                          # quelques tours de k-means
            lab = (((X[:, None, :] - means[None]) ** 2).sum(-1)).argmin(1)
            for j in range(k):
                if np.any(lab == j):
                    means[j] = X[lab == j].mean(0)
        self.means = means
        self.var = np.tile(X.var(0) + self.reg, (k, 1))
        self.w = np.full(k, 1.0 / k)
        prev = -np.inf
        for _ in range(self.iters):
            logp = self._comp_logprob(X) + np.log(self.w)
            lse = _logsumexp(logp)
            resp = np.exp(logp - lse[:, None])
            nk = resp.sum(0) + 1e-10
            self.w = nk / n
            self.means = (resp.T @ X) / nk[:, None]
            self.var = np.maximum((resp.T @ X ** 2) / nk[:, None] - self.means ** 2 + self.reg, self.reg)
            ll = float(lse.mean())
            if abs(ll - prev) < 1e-4:
                break
            prev = ll
        return self

    def score(self, X):
        """Log-vraisemblance moyenne par image (comme GaussianMixture.score)."""
        X = np.asarray(X, dtype=np.float64)
        return float(_logsumexp(self._comp_logprob(X) + np.log(self.w)).mean())


class GmmSpeakerID:
    name = "gmm"
    default_threshold = property(lambda self: C.GMM_ACCEPT_OFFSET)

    def __init__(self):
        self.profiles = {}                      # nom -> {"gmm": DiagGMM, "thr": float}
        for name in C.SPEAKERS:
            p = os.path.join(PROFILE_DIR, f"{name}.gmm.npz")
            if os.path.exists(p):
                z = np.load(p)
                g = DiagGMM(len(z["w"]))
                g.w, g.means, g.var = z["w"], z["means"], z["var"]
                self.profiles[name] = {"gmm": g, "thr": float(z["thr"])}

    def enroll(self, name, audio):
        X = dsp.mfcc(np.asarray(audio, dtype=np.float32))
        gmm = DiagGMM(C.GMM_COMPONENTS).fit(X)
        # seuil de rejet à partir des scores de petits morceaux de la voix (méthode de Safaa)
        chunks = [gmm.score(X[i:i + 100]) for i in range(0, len(X) - 100, 50)] or [gmm.score(X)]
        thr = float(np.mean(chunks) - 3 * np.std(chunks) - 1.0)
        os.makedirs(PROFILE_DIR, exist_ok=True)
        np.savez(os.path.join(PROFILE_DIR, f"{name}.gmm.npz"),
                 w=gmm.w, means=gmm.means, var=gmm.var, thr=thr, frames=len(X))
        self.profiles[name] = {"gmm": gmm, "thr": thr}
        return {"images": len(X), "seuil": thr}

    def raw(self, audio):
        """Log-vraisemblance moyenne de l'audio sous chaque profil, ou None si trop court."""
        feats = dsp.mfcc(np.asarray(audio, dtype=np.float32))
        if len(feats) < 20:
            return None
        return {n: p["gmm"].score(feats) for n, p in self.profiles.items()}

    def scores(self, audio):
        """Score de chaque personne = avantage sur la moyenne des AUTRES profils (rapport de
        vraisemblance). Le meilleur profil est celui de plus forte vraisemblance, comme en GMM
        classique ; comparer à la moyenne des autres évite qu'un profil « large » (qui donne de
        bons scores à tout, bruit compris) l'emporte. Si la voix ne ressemble à personne
        (vraisemblance sous le seuil propre du meilleur profil), tous les scores sont à -50."""
        raw = self.raw(audio)
        if raw is None:                         # trop court pour décider
            return {n: -99.0 for n in self.profiles}
        names = list(raw)
        best = max(raw, key=raw.get)
        if raw[best] < self.profiles[best]["thr"] - C.GMM_ABS_SLACK:
            return {n: -50.0 for n in names}
        if len(names) == 1:
            return {best: raw[best] - self.profiles[best]["thr"] + C.GMM_ACCEPT_OFFSET}
        return {n: raw[n] - float(np.mean([raw[m] for m in names if m != n])) for n in names}

    def identify(self, audio):
        if not self.profiles:
            return "Inconnu", 0.0
        s = self.scores(audio)
        best = max(s, key=s.get)
        return (best if s[best] >= C.GMM_ACCEPT_OFFSET else "Inconnu"), s[best]