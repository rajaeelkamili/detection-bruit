import React, { useCallback, useEffect, useState } from "react";
import { Platform, Pressable, ScrollView, StatusBar, StyleSheet, Text, View } from "react-native";
import { api } from "./src/api";
import { API_URL } from "./src/config";
import type { Snapshot, Speaker, Stat } from "./src/types";

const C = {
  bg: "#0b0e17", card: "#141a2e", line: "#232b47", text: "#eef1fb", dim: "#8d96b5",
  info: "#10b981", chat: "#3b82f6", noise: "#ef4444", accent: "#6366f1",
};
const LABELS: Record<string, string> = {
  information: "Information", bavardage: "Bavardage", bruit: "Bruit", cri: "Cri",
};
const labelColor = (l: string) => (l === "information" ? C.info : l === "bavardage" ? C.chat : C.noise);

function PersonCard({ p, liveText }: { p: Stat; liveText?: string }) {
  const info = Math.round(p.info_pct);
  const noise = Math.round(p.noise_pct);
  return (
    <View style={s.card}>
      <View style={s.row}>
        <Text style={s.name}>{p.name}</Text>
        <Text style={s.db}>
          {p.n_utterances ? Math.round(p.avg_db) : "–"}
          <Text style={s.unit}> dB</Text>
        </Text>
      </View>
      <View style={s.track}>
        <View style={{ flex: p.info_pct, backgroundColor: C.info }} />
        <View style={{ flex: p.noise_pct, backgroundColor: C.noise }} />
      </View>
      {liveText ? <Text style={s.live}>{liveText} …</Text> : null}
      <Text style={s.dim}>
        Information {info} %, bruit {noise} %, {p.n_utterances} phrase{p.n_utterances > 1 ? "s" : ""}
      </Text>
    </View>
  );
}

export default function App() {
  const [tab, setTab] = useState<"live" | "voices">("live");
  const [snap, setSnap] = useState<Snapshot | null>(null);
  const [speakers, setSpeakers] = useState<Speaker[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(async () => {
    try {
      setSnap(await api.snapshot());
      setError(null);
    } catch (e) {
      setError((e as Error).message);
    }
  }, []);

  useEffect(() => {
    refresh();
    const id = setInterval(refresh, 1000);
    return () => clearInterval(id);
  }, [refresh]);

  useEffect(() => {
    if (tab !== "voices") return;
    api.speakers().then(setSpeakers).catch((e) => setError((e as Error).message));
  }, [tab]);

  const running = snap?.status === "running";
  const toggle = async () => {
    setBusy(true);
    try {
      if (running) await api.stop();
      else await api.start("demo");
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const people = snap ? Object.values(snap.speakers) : [];
  const recent = snap ? snap.history.slice(-6).reverse() : [];
  const source = snap?.mode === "demo" ? "simulation" : "micro du PC";

  return (
    <View style={s.root}>
      <StatusBar barStyle="light-content" />
      <Text style={s.title}>SoundScope</Text>

      {error && (
        <View style={s.err}>
          <Text style={s.errText}>{error}</Text>
          <Text style={s.errHint}>Adresse utilisée : {API_URL}</Text>
        </View>
      )}

      <View style={s.tabs}>
        {(["live", "voices"] as const).map((t) => (
          <Pressable key={t} style={[s.tab, tab === t && s.tabOn]} onPress={() => setTab(t)}>
            <Text style={[s.tabText, tab === t && s.tabTextOn]}>{t === "live" ? "Écoute" : "Voix de l'équipe"}</Text>
          </Pressable>
        ))}
      </View>

      <ScrollView contentContainerStyle={s.body}>
        {tab === "live" ? (
          <>
            <View style={s.card}>
              <View style={s.row}>
                <View style={[s.dot, { backgroundColor: running ? C.info : C.dim }]} />
                <Text style={s.status}>{running ? `Écoute en cours (${source})` : "Écoute arrêtée"}</Text>
              </View>
              <Pressable style={[s.btn, running && s.btnStop, busy && { opacity: 0.6 }]} onPress={toggle} disabled={busy}>
                <Text style={s.btnText}>{running ? "Arrêter l'écoute" : "Démarrer la simulation"}</Text>
              </Pressable>
              <Text style={s.dim}>Pour utiliser le micro, démarre l'écoute depuis l'interface web : ce téléphone affiche les résultats.</Text>
            </View>

            {people.length === 0 && (
              <Text style={s.empty}>Aucune parole analysée pour l'instant. Démarre l'écoute pour voir les niveaux par personne.</Text>
            )}
            {people.map((p) => (
              <PersonCard key={p.name} p={p} liveText={snap?.live?.who === p.name ? snap.live.text : undefined} />
            ))}

            {recent.length > 0 && <Text style={s.section}>Dernières phrases</Text>}
            {recent.map((u) => (
              <View key={u.id} style={[s.utt, { borderLeftColor: labelColor(u.label) }]}>
                <Text style={s.uttHead}>{u.speaker}, {LABELS[u.label] ?? u.label}, {Math.round(u.db_level)} dB</Text>
                <Text style={s.uttText}>{u.transcript}</Text>
              </View>
            ))}
          </>
        ) : (
          speakers.map((sp) => (
            <View key={sp.name} style={s.card}>
              <View style={s.row}>
                <Text style={s.name}>{sp.name}</Text>
                <Text style={{ color: sp.enrolled ? C.info : C.noise, fontWeight: "600" }}>
                  {sp.enrolled ? "Profil prêt" : "Non enregistré"}
                </Text>
              </View>
              {sp.enrolled && <Text style={s.dim}>Qualité de l'enregistrement : {sp.quality}</Text>}
            </View>
          ))
        )}
      </ScrollView>
    </View>
  );
}

const s = StyleSheet.create({
  root: { flex: 1, backgroundColor: C.bg, paddingTop: Platform.OS === "android" ? (StatusBar.currentHeight ?? 24) + 12 : 56 },
  title: { color: C.text, fontSize: 28, fontWeight: "700", paddingHorizontal: 20, marginBottom: 12 },
  tabs: { flexDirection: "row", marginHorizontal: 20, backgroundColor: C.card, borderRadius: 12, padding: 4 },
  tab: { flex: 1, paddingVertical: 10, borderRadius: 9, alignItems: "center" },
  tabOn: { backgroundColor: C.accent },
  tabText: { color: C.dim, fontWeight: "600" },
  tabTextOn: { color: "#fff" },
  body: { padding: 20, gap: 14 },
  card: { backgroundColor: C.card, borderRadius: 16, padding: 16, gap: 10, borderWidth: 1, borderColor: C.line },
  row: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 10 },
  name: { color: C.text, fontSize: 18, fontWeight: "600" },
  db: { color: C.text, fontSize: 30, fontWeight: "700" },
  unit: { color: C.dim, fontSize: 14, fontWeight: "500" },
  track: { flexDirection: "row", height: 8, borderRadius: 4, overflow: "hidden", backgroundColor: C.line },
  dim: { color: C.dim, fontSize: 13, lineHeight: 18 },
  live: { color: C.text, fontSize: 15, lineHeight: 21, fontStyle: "italic", opacity: 0.85 },
  dot: { width: 10, height: 10, borderRadius: 5 },
  status: { color: C.text, fontSize: 16, fontWeight: "600", flex: 1, marginLeft: 8 },
  btn: { backgroundColor: C.accent, borderRadius: 12, paddingVertical: 14, alignItems: "center" },
  btnStop: { backgroundColor: C.noise },
  btnText: { color: "#fff", fontSize: 16, fontWeight: "700" },
  empty: { color: C.dim, textAlign: "center", marginVertical: 16, lineHeight: 20 },
  section: { color: C.text, fontSize: 16, fontWeight: "600", marginTop: 6 },
  utt: { backgroundColor: C.card, borderRadius: 12, padding: 12, borderLeftWidth: 4, gap: 4 },
  uttHead: { color: C.dim, fontSize: 12 },
  uttText: { color: C.text, fontSize: 15, lineHeight: 21 },
  err: { backgroundColor: "#3a1519", borderRadius: 12, marginHorizontal: 20, marginBottom: 12, padding: 12, gap: 2 },
  errText: { color: "#fecaca", fontWeight: "600" },
  errHint: { color: "#fca5a5", fontSize: 12 },
});
