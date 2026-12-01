import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  ActivityIndicator,
  Animated,
  Easing,
  Platform,
  Pressable,
  RefreshControl,
  ScrollView,
  StatusBar,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { activateKeepAwakeAsync, deactivateKeepAwake } from "expo-keep-awake";
import { api } from "./src/api";
import { API_URL } from "./src/config";
import { micAvailable, startPhoneMic, stopPhoneMic } from "./src/mic";
import type { Snapshot, Speaker, Stat } from "./src/types";

const C = {
  bg: "#0b0e17", card: "#141a2e", line: "#232b47", text: "#eef1fb", dim: "#8d96b5",
  info: "#10b981", chat: "#3b82f6", warn: "#f59e0b", noise: "#ef4444", accent: "#6366f1",
};
const PERSONAS: Record<string, string> = { Rajae: "#7c3aed", Houda: "#f43f5e", Ibtissam: "#0d9488", Safaa: "#d97706" };
const personaColor = (name: string) => PERSONAS[name] ?? C.accent;
const LABELS: Record<string, string> = { information: "Information", bavardage: "Bavardage", bruit: "Bruit", cri: "Cri" };
const labelColor = (l: string) => (l === "information" ? C.info : l === "bavardage" ? C.chat : C.noise);

// Mêmes seuils que les interfaces web et Streamlit.
const ZONES = [
  { limit: 50, label: "Calme", emoji: "🌿", color: "#2ee59d" },
  { limit: 65, label: "Dialogue", emoji: "💬", color: "#38bdf8" },
  { limit: 78, label: "Bruyant", emoji: "📢", color: "#f0a020" },
  { limit: Infinity, label: "Cris", emoji: "🚨", color: "#ef5b5b" },
];
const zone = (db: number) => ZONES.find((z) => db < z.limit) ?? ZONES[ZONES.length - 1];
const dbColor = (db: number) => zone(db).color;

function fmtDuration(seconds: number) {
  const s = Math.round(seconds);
  if (s < 60) return `${s} s`;
  return `${Math.floor(s / 60)} min ${String(s % 60).padStart(2, "0")}`;
}

function Avatar({ name }: { name: string }) {
  return (
    <View style={[s.avatar, { backgroundColor: personaColor(name) }]}>
      <Text style={s.initial}>{name.slice(0, 1).toUpperCase()}</Text>
    </View>
  );
}

function EmptyState({ icon, title, text }: { icon: string; title: string; text: string }) {
  return (
    <View style={s.emptyCard}>
      <Text style={s.emptyIcon}>{icon}</Text>
      <Text style={s.emptyTitle}>{title}</Text>
      <Text style={s.empty}>{text}</Text>
    </View>
  );
}

function Kpi({ label, value, suffix, color }: { label: string; value: string; suffix?: string; color: string }) {
  return (
    <View style={[s.kpi, { borderColor: `${color}44` }]}>
      <Text style={s.kpiLabel}>{label}</Text>
      <Text style={[s.kpiValue, { color }]}>
        {value}
        {suffix ? <Text style={s.kpiSuffix}>{suffix}</Text> : null}
      </Text>
    </View>
  );
}

function LiveOrb({ db, running, activeName, hasData }: { db: number; running: boolean; activeName?: string; hasData: boolean }) {
  const z = zone(db);
  const pulse = useRef(new Animated.Value(0)).current;

  useEffect(() => {
    if (!running) {
      pulse.stopAnimation();
      pulse.setValue(0);
      return;
    }
    const loop = Animated.loop(
      Animated.sequence([
        Animated.timing(pulse, { toValue: 1, duration: 1500, easing: Easing.out(Easing.ease), useNativeDriver: true }),
        Animated.timing(pulse, { toValue: 0, duration: 0, useNativeDriver: true }),
      ])
    );
    loop.start();
    return () => loop.stop();
  }, [running, pulse]);

  const scale = pulse.interpolate({ inputRange: [0, 1], outputRange: [1, 1.42] });
  const opacity = pulse.interpolate({ inputRange: [0, 1], outputRange: [0.55, 0] });

  return (
    <View style={s.orbWrap}>
      <Animated.View style={[s.orbPulse, { borderColor: z.color, transform: [{ scale }], opacity }]} />
      <View style={[s.orb, { borderColor: z.color, shadowColor: z.color }]}>
        <Text style={[s.orbDb, { color: hasData ? z.color : C.dim }]}>{hasData ? Math.round(db) : "–"}</Text>
        <Text style={s.orbUnit}>dB</Text>
        <Text style={[s.orbZone, { color: hasData ? z.color : C.dim }]}>
          {hasData ? `${z.emoji} ${z.label}` : "En attente"}
        </Text>
        <Text style={s.orbHint}>
          {running ? (activeName ? `${activeName} parle` : "écoute du micro…") : "écoute arrêtée"}
        </Text>
      </View>
    </View>
  );
}

function PersonCard({ p, active, liveText }: { p: Stat; active: boolean; liveText?: string }) {
  const color = personaColor(p.name);
  const hasData = p.n_utterances > 0;
  const z = zone(p.avg_db);
  return (
    <View style={[s.card, active && { borderColor: color, borderWidth: 2, shadowColor: color, shadowOpacity: 0.45, shadowRadius: 12, elevation: 8 }]}>
      <View style={s.row}>
        <View style={s.who}>
          <Avatar name={p.name} />
          <View>
            <Text style={s.name}>{p.name}</Text>
            {active ? (
              <Text style={[s.speaking, { color }]}>● En cours de parole</Text>
            ) : hasData ? (
              <Text style={s.sub}>{fmtDuration(p.total_duration_s)} de parole</Text>
            ) : null}
          </View>
        </View>
        <Text style={[s.db, { color: hasData ? z.color : C.dim }]}>
          {hasData ? Math.round(p.avg_db) : "–"}
          <Text style={s.unit}> dB</Text>
        </Text>
      </View>
      <View style={s.track}>
        <View style={{ flex: Math.max(0, p.info_pct), backgroundColor: C.info }} />
        <View style={{ flex: Math.max(0, p.noise_pct), backgroundColor: C.noise }} />
        <View style={{ flex: Math.max(0, 100 - p.info_pct - p.noise_pct) }} />
      </View>
      {liveText ? <Text style={s.live}>{liveText} …</Text> : null}
      <Text style={s.dim}>
        Information {Math.round(p.info_pct)} %, bruit {Math.round(p.noise_pct)} %, {p.n_utterances} phrase{p.n_utterances > 1 ? "s" : ""}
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
  const [mode, setMode] = useState<"mic" | "demo">(micAvailable() ? "mic" : "demo");
  const [micOn, setMicOn] = useState(false);
  const [liveWs, setLiveWs] = useState<{ who: string; text: string; at: number } | null>(null);
  const [now, setNow] = useState(Date.now());
  const [lastOk, setLastOk] = useState<number | null>(null);
  const [pulse, setPulse] = useState<{ name: string; until: number } | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const lastStamp = useRef<number | null>(null);

  const refresh = useCallback(async () => {
    try {
      setSnap(await api.snapshot());
      setError(null);
      setLastOk(Date.now());
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setNow(Date.now());
    }
  }, []);

  useEffect(() => {
    refresh();
    const id = setInterval(refresh, 1000);
    return () => clearInterval(id);
  }, [refresh]);

  const onRefresh = useCallback(async () => {
    setRefreshing(true);
    await refresh();
    setRefreshing(false);
  }, [refresh]);

  // Texte provisoire reçu en direct (WebSocket), sans attendre la lecture de l'état.
  useEffect(() => {
    let ws: WebSocket | null = null;
    let timer: ReturnType<typeof setTimeout> | null = null;
    let closed = false;
    const connect = () => {
      ws = new WebSocket(API_URL.replace(/^http/, "ws") + "/ws/dashboard");
      ws.onmessage = (e) => {
        try {
          const msg = JSON.parse(String(e.data));
          if (msg.type === "live") setLiveWs(msg.text ? { who: msg.who, text: msg.text, at: Date.now() } : null);
          else if (msg.type === "utterance") {
            setLiveWs(null);
            refresh();
          }
        } catch {}
      };
      ws.onclose = () => {
        if (!closed) timer = setTimeout(connect, 2000);
      };
    };
    connect();
    return () => {
      closed = true;
      if (timer) clearTimeout(timer);
      ws?.close();
    };
  }, [refresh]);

  useEffect(() => {
    if (tab !== "voices") return;
    api.speakers().then(setSpeakers).catch((e) => setError((e as Error).message));
  }, [tab]);

  useEffect(() => {
    const last = snap?.history[snap.history.length - 1];
    if (!last || last.timestamp === lastStamp.current) return;
    const firstLoad = lastStamp.current === null;
    lastStamp.current = last.timestamp;
    if (!firstLoad) setPulse({ name: last.speaker, until: Date.now() + 4000 });
  }, [snap]);

  const running = snap?.status === "running";
  const loading = snap?.status === "loading";

  useEffect(() => {
    if (running) Promise.resolve(activateKeepAwakeAsync("soundscope")).catch(() => {});
    else Promise.resolve(deactivateKeepAwake("soundscope")).catch(() => {});
  }, [running]);

  // Si l'écoute est arrêtée ailleurs (interface web), on coupe aussi le micro du téléphone.
  useEffect(() => {
    const st = snap?.status;
    if (micOn && (st === "stopped" || st === "error" || st === "idle")) {
      stopPhoneMic();
      setMicOn(false);
    }
  }, [snap?.status, micOn]);

  const toggle = async () => {
    setBusy(true);
    try {
      if (running || loading) {
        await stopPhoneMic();
        setMicOn(false);
        await api.stop();
      } else if (mode === "mic") {
        await api.start("mic");
        await refresh();
        await startPhoneMic((msg) => setError(msg));
        setMicOn(true);
      } else {
        await api.start("demo");
      }
      await refresh();
    } catch (e) {
      await stopPhoneMic();
      setMicOn(false);
      api.stop().catch(() => {});
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const people = snap ? Object.values(snap.speakers) : [];
  const recent = snap ? snap.history.slice(-6).reverse() : [];
  const source = snap?.mode === "demo" ? "simulation" : "micro";
  const pulsing = pulse !== null && now < pulse.until;
  const live = liveWs && now - liveWs.at < 6000 ? liveWs : snap?.live ?? null;
  const activeName = live?.who || (pulsing ? pulse!.name : undefined);
  const lastDb = snap && snap.history.length ? snap.history[snap.history.length - 1].db_level : 0;
  const loud = pulsing && lastDb >= 100;
  const ago = lastOk ? Math.max(0, Math.round((now - lastOk) / 1000)) : null;
  const freshColor = ago === null ? C.noise : ago <= 3 ? C.info : ago <= 10 ? C.warn : C.noise;

  const totalUtterances = people.reduce((sum, p) => sum + p.n_utterances, 0);
  const weighted = (key: "info_pct" | "noise_pct") =>
    totalUtterances
      ? Math.round(people.reduce((sum, p) => sum + p[key] * p.n_utterances, 0) / totalUtterances)
      : 0;
  const infoPct = weighted("info_pct");
  const noisePct = weighted("noise_pct");
  const avgDb = totalUtterances
    ? people.reduce((sum, p) => sum + p.avg_db * p.n_utterances, 0) / totalUtterances
    : 0;
  const currentZone = zone(lastDb);

  return (
    <View style={s.root}>
      <StatusBar barStyle="light-content" />
      <View style={s.head}>
        <View style={s.headText}>
          <Text style={s.title}>SoundScope</Text>
          <View style={s.fresh}>
            <View style={[s.dot, { backgroundColor: freshColor }]} />
            <Text style={s.freshText}>{ago === null ? "En attente du backend" : `Mis à jour il y a ${ago} s`}</Text>
          </View>
        </View>
        {running ? (
          <View style={[s.zonePill, { borderColor: `${currentZone.color}66` }]}>
            <Text style={[s.zonePillText, { color: currentZone.color }]}>
              {currentZone.emoji} {currentZone.label}
            </Text>
          </View>
        ) : null}
      </View>

      {error && (
        <View style={s.err}>
          <Text style={s.errText}>{error}</Text>
          <Text style={s.errHint}>Adresse utilisée : {API_URL}</Text>
          <Pressable style={s.retry} onPress={refresh}>
            <Text style={s.retryText}>Réessayer</Text>
          </Pressable>
        </View>
      )}

      {loud && (
        <View style={s.alert}>
          <Text style={s.alertText}>Alerte : niveau sonore au-dessus de 100 dB ({Math.round(lastDb)} dB)</Text>
        </View>
      )}

      <View style={s.tabs}>
        {(["live", "voices"] as const).map((t) => (
          <Pressable key={t} style={[s.tab, tab === t && s.tabOn]} onPress={() => setTab(t)}>
            <Text style={[s.tabText, tab === t && s.tabTextOn]}>{t === "live" ? "Écoute" : "Voix de l'équipe"}</Text>
          </Pressable>
        ))}
      </View>

      <ScrollView
        contentContainerStyle={s.body}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={C.accent} colors={[C.accent]} />}
      >
        {tab === "live" ? (
          <>
            <LiveOrb db={lastDb} running={!!running} activeName={activeName} hasData={!!snap?.history.length} />

            <View style={s.kpis}>
              <Kpi label="Phrases" value={String(totalUtterances)} color={C.accent} />
              <Kpi label="Information" value={String(infoPct)} suffix="%" color={C.info} />
              <Kpi label="Bruit" value={String(noisePct)} suffix="%" color={C.noise} />
              <Kpi label="Moyenne" value={String(Math.round(avgDb))} suffix=" dB" color={dbColor(avgDb)} />
            </View>

            <View style={s.card}>
              <View style={s.row}>
                {loading ? (
                  <ActivityIndicator color={C.warn} size="small" />
                ) : (
                  <View style={[s.dot, { backgroundColor: running ? C.info : C.dim }]} />
                )}
                <Text style={s.status}>
                  {loading ? "Chargement de Whisper et des voix…" : running ? `Écoute en cours (${source})` : "Écoute arrêtée"}
                </Text>
              </View>
              {!running && !loading && (
                <View style={[s.tabs, { marginHorizontal: 0 }]}>
                  {(micAvailable() ? (["mic", "demo"] as const) : (["demo"] as const)).map((m) => (
                    <Pressable key={m} style={[s.tab, mode === m && s.tabOn]} onPress={() => setMode(m)}>
                      <Text style={[s.tabText, mode === m && s.tabTextOn]}>{m === "mic" ? "Micro du téléphone" : "Simulation"}</Text>
                    </Pressable>
                  ))}
                </View>
              )}
              <Pressable style={[s.btn, (running || loading) && s.btnStop, busy && { opacity: 0.6 }]} onPress={toggle} disabled={busy}>
                <Text style={s.btnText}>
                  {loading ? "Annuler le chargement" : running ? "Arrêter l'écoute" : mode === "mic" ? "Démarrer avec le micro" : "Démarrer la simulation"}
                </Text>
              </Pressable>
              {!micAvailable() && (
                <Text style={s.dim}>
                  Micro du téléphone indisponible dans Expo Go : démarre l'écoute depuis le web ou Streamlit, ce téléphone affiche les résultats.
                </Text>
              )}
              <Text style={s.dim}>
                {mode === "mic"
                  ? "Le téléphone envoie le son au backend, qui identifie les voix et affiche les résultats ici et sur le web."
                  : "La simulation génère de fausses phrases pour tester l'affichage."}
              </Text>
            </View>

            {live && !people.some((p) => p.name === live.who) ? (
              <View style={s.card}>
                <Text style={s.dim}>Parole en cours</Text>
                <Text style={s.live}>{live.text} …</Text>
              </View>
            ) : null}

            {people.length === 0 ? (
              <EmptyState
                icon="🎙️"
                title="Prêt à écouter"
                text="Démarre l'écoute : les cartes de chacun se rempliront ici avec le temps de parole, le niveau sonore et les phrases analysées."
              />
            ) : null}

            {people.map((p) => (
              <PersonCard
                key={p.name}
                p={p}
                active={activeName === p.name && !!running}
                liveText={live && live.who === p.name ? live.text : undefined}
              />
            ))}

            {recent.length > 0 && <Text style={s.section}>Dernières phrases</Text>}
            {recent.map((u, i) => (
              <View key={`${u.timestamp}-${i}`} style={[s.utt, { borderLeftColor: labelColor(u.label) }]}>
                <Text style={s.uttHead}>{u.speaker}, {LABELS[u.label] ?? u.label}, {Math.round(u.db_level)} dB</Text>
                <Text style={s.uttText}>{u.transcript}</Text>
              </View>
            ))}
          </>
        ) : speakers.length === 0 ? (
          <EmptyState
            icon="👥"
            title="Aucune voix enregistrée"
            text="Ajoute et enregistre les voix depuis l'interface web ou Streamlit : elles apparaîtront ici, prêtes à être reconnues."
          />
        ) : (
          speakers.map((sp) => (
            <View key={sp.name} style={s.card}>
              <View style={s.row}>
                <View style={s.who}>
                  <Avatar name={sp.name} />
                  <Text style={s.name}>{sp.name}</Text>
                </View>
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
  head: { paddingHorizontal: 20, marginBottom: 12, flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 12 },
  headText: { gap: 4, flexShrink: 1 },
  title: { color: C.text, fontSize: 28, fontWeight: "700" },
  fresh: { flexDirection: "row", alignItems: "center", gap: 8 },
  freshText: { color: C.dim, fontSize: 12 },
  zonePill: { borderWidth: 1, borderRadius: 999, paddingVertical: 6, paddingHorizontal: 12, backgroundColor: "rgba(255,255,255,0.04)" },
  zonePillText: { fontSize: 12, fontWeight: "700" },
  tabs: { flexDirection: "row", marginHorizontal: 20, backgroundColor: C.card, borderRadius: 12, padding: 4 },
  tab: { flex: 1, paddingVertical: 10, borderRadius: 9, alignItems: "center" },
  tabOn: { backgroundColor: C.accent },
  tabText: { color: C.dim, fontWeight: "600" },
  tabTextOn: { color: "#fff" },
  body: { padding: 20, gap: 14 },

  orbWrap: { alignItems: "center", justifyContent: "center", paddingVertical: 12 },
  orbPulse: { position: "absolute", width: 168, height: 168, borderRadius: 84, borderWidth: 2 },
  orb: {
    width: 168, height: 168, borderRadius: 84, borderWidth: 2,
    alignItems: "center", justifyContent: "center", backgroundColor: "rgba(20,26,46,0.85)",
    shadowOpacity: 0.5, shadowRadius: 24, shadowOffset: { width: 0, height: 0 }, elevation: 10,
  },
  orbDb: { fontSize: 52, fontWeight: "900", lineHeight: 56 },
  orbUnit: { color: C.dim, fontSize: 12, fontWeight: "600", letterSpacing: 2, marginTop: -4 },
  orbZone: { fontSize: 14, fontWeight: "800", marginTop: 6 },
  orbHint: { color: C.dim, fontSize: 11, marginTop: 2 },

  kpis: { flexDirection: "row", gap: 8 },
  kpi: { flex: 1, backgroundColor: C.card, borderRadius: 14, borderWidth: 1, paddingVertical: 10, paddingHorizontal: 8, gap: 2 },
  kpiLabel: { color: C.dim, fontSize: 9, fontWeight: "700", textTransform: "uppercase", letterSpacing: 0.8 },
  kpiValue: { fontSize: 20, fontWeight: "800" },
  kpiSuffix: { fontSize: 11, fontWeight: "600" },

  card: {
    backgroundColor: C.card, borderRadius: 16, padding: 16, gap: 10, borderWidth: 1, borderColor: C.line,
    shadowColor: "#000", shadowOpacity: 0.2, shadowRadius: 8, shadowOffset: { width: 0, height: 4 },
  },
  row: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 10 },
  who: { flexDirection: "row", alignItems: "center", gap: 12 },
  avatar: { width: 40, height: 40, borderRadius: 20, alignItems: "center", justifyContent: "center" },
  initial: { color: "#fff", fontSize: 18, fontWeight: "700" },
  name: { color: C.text, fontSize: 18, fontWeight: "600" },
  speaking: { fontSize: 12, fontWeight: "700" },
  sub: { color: C.dim, fontSize: 12 },
  db: { fontSize: 30, fontWeight: "700" },
  unit: { color: C.dim, fontSize: 14, fontWeight: "500" },
  track: { flexDirection: "row", height: 8, borderRadius: 4, overflow: "hidden", backgroundColor: C.line },
  dim: { color: C.dim, fontSize: 13, lineHeight: 18 },
  live: { color: C.text, fontSize: 15, lineHeight: 21, fontStyle: "italic", opacity: 0.85 },
  dot: { width: 10, height: 10, borderRadius: 5 },
  status: { color: C.text, fontSize: 16, fontWeight: "600", flex: 1, marginLeft: 8 },
  btn: { backgroundColor: C.accent, borderRadius: 12, paddingVertical: 14, alignItems: "center" },
  btnStop: { backgroundColor: C.noise },
  btnText: { color: "#fff", fontSize: 16, fontWeight: "700" },

  emptyCard: {
    alignItems: "center", paddingVertical: 34, paddingHorizontal: 24, gap: 8,
    backgroundColor: "rgba(255,255,255,0.03)", borderRadius: 18, borderWidth: 1, borderStyle: "dashed", borderColor: C.line,
  },
  emptyIcon: { fontSize: 38 },
  emptyTitle: { color: C.text, fontSize: 17, fontWeight: "700" },
  empty: { color: C.dim, textAlign: "center", lineHeight: 20 },

  section: { color: C.text, fontSize: 16, fontWeight: "600", marginTop: 6 },
  utt: { backgroundColor: C.card, borderRadius: 12, padding: 12, borderLeftWidth: 4, gap: 4 },
  uttHead: { color: C.dim, fontSize: 12 },
  uttText: { color: C.text, fontSize: 15, lineHeight: 21 },
  err: { backgroundColor: "#3a1519", borderRadius: 12, marginHorizontal: 20, marginBottom: 12, padding: 12, gap: 4 },
  errText: { color: "#fecaca", fontWeight: "600" },
  errHint: { color: "#fca5a5", fontSize: 12 },
  retry: { alignSelf: "flex-start", marginTop: 4, backgroundColor: "#ef4444", borderRadius: 8, paddingVertical: 8, paddingHorizontal: 14 },
  retryText: { color: "#fff", fontWeight: "700" },
  alert: { backgroundColor: C.noise, borderRadius: 12, marginHorizontal: 20, marginBottom: 12, padding: 12 },
  alertText: { color: "#fff", fontWeight: "700" },
});
