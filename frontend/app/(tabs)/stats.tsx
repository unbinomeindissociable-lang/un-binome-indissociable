import { useQuery } from "@tanstack/react-query";
import { useRouter } from "expo-router";
import { Pressable, RefreshControl, ScrollView, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api } from "@/src/api";
import { Badge, Button, Container, Icon, ProgressBar, StateView } from "@/src/components/ui";
import { formatDate } from "@/src/constants";
import { usesNativeTabs } from "@/src/navigation";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";
import type { HistoryItem, Stats } from "./index";

export default function StatsScreen() {
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const { colors } = useTheme();
  const styles = useStyles();
  const bottomChrome = usesNativeTabs ? insets.bottom : 0;
  const stats = useQuery({ queryKey: ["me", "stats"], queryFn: () => api<Stats>("/me/stats") });
  const history = useQuery({ queryKey: ["me", "history", 50], queryFn: () => api<HistoryItem[]>("/me/history?limit=50") });
  const mistakes = useQuery({ queryKey: ["me", "mistakes"], queryFn: () => api<{ id: string; prompt: string; created_at: string }[]>("/me/mistakes?limit=10") });
  const s = stats.data;
  const refresh = () => { stats.refetch(); history.refetch(); mistakes.refetch(); };

  return (
    <View style={styles.root} testID="stats-screen">
      <View style={[styles.header, { paddingTop: insets.top + spacing.md }]}>
        <Container><Text style={styles.title}>Résultats & statistiques</Text></Container>
      </View>
      <ScrollView contentContainerStyle={{ padding: spacing.lg, paddingBottom: bottomChrome + spacing.xl }} refreshControl={<RefreshControl refreshing={stats.isRefetching} onRefresh={refresh} />}>
        <Container style={{ gap: spacing.lg }}>
          <StateView loading={stats.isLoading} error={stats.error} onRetry={refresh} />
          {s ? (
            <>
              <View style={styles.grid}>
                <Tile label="Taux de réussite" value={`${s.accuracy}%`} icon="target" testID="stats-accuracy" />
                <Tile label="Questions répondues" value={String(s.questions_answered)} icon="help-circle-outline" testID="stats-answered" />
                <Tile label="Bonnes réponses" value={String(s.correct_answers)} icon="check-circle" testID="stats-correct" />
                <Tile label="Erreurs enregistrées" value={String(s.mistakes)} icon="close-circle" testID="stats-mistakes" />
              </View>

              <Text style={styles.section}>Par spécialité</Text>
              {s.per_specialty.map((p) => (
                <View key={p.id} style={styles.card}>
                  <View style={{ flexDirection: "row", justifyContent: "space-between" }}>
                    <Text style={styles.cardTitle}>{p.title}</Text>
                    <Text style={styles.cardMeta}>{p.attempts} exercice{p.attempts > 1 ? "s" : ""}</Text>
                  </View>
                  <View style={styles.barRow}>
                    <Text style={styles.barLabel}>Cours</Text>
                    <ProgressBar value={p.total_courses ? (100 * p.completed_courses) / p.total_courses : 0} color={colors.brandPrimary} />
                    <Text style={styles.barVal}>{p.completed_courses}/{p.total_courses}</Text>
                  </View>
                  <View style={styles.barRow}>
                    <Text style={styles.barLabel}>Réussite</Text>
                    <ProgressBar value={p.accuracy} />
                    <Text style={styles.barVal}>{p.attempts ? `${p.accuracy}%` : "—"}</Text>
                  </View>
                </View>
              ))}

              <Text style={styles.section}>Erreurs récentes</Text>
              {s.to_review ? (
                <Button label={`Réviser mes erreurs (${s.to_review})`} variant="secondary" icon="restore" onPress={() => router.push("/quiz/review")} testID="stats-review-button" />
              ) : null}
              {(mistakes.data ?? []).length === 0 ? (
                <Text style={styles.emptyText}>Aucune erreur enregistrée pour l’instant.</Text>
              ) : (
                mistakes.data!.map((m) => (
                  <View key={m.id} style={styles.mistake}>
                    <Icon name="alert-circle" size={20} color={colors.error} />
                    <Text style={styles.mistakeText} numberOfLines={2}>{m.prompt}</Text>
                  </View>
                ))
              )}

              <Text style={styles.section}>Historique des exercices</Text>
              {(history.data ?? []).length === 0 ? (
                <Text style={styles.emptyText} testID="history-empty">Vous n’avez encore réalisé aucun exercice.</Text>
              ) : (
                history.data!.map((h) => <HistoryRow key={h.id} item={h} onPress={() => router.push(`/results/${h.id}`)} />)
              )}
            </>
          ) : null}
        </Container>
      </ScrollView>
    </View>
  );
}

export function HistoryRow({ item, onPress }: { item: HistoryItem; onPress: () => void }) {
  const styles = useStyles();
  const { colors } = useTheme();
  return (
    <Pressable testID={`history-item-${item.id}`} onPress={onPress} style={({ pressed }) => [styles.hist, pressed && { opacity: 0.8 }]}>
      <View style={{ flex: 1 }}>
        <Text style={styles.cardTitle} numberOfLines={1}>{item.course_title}</Text>
        <Text style={styles.cardMeta}>{formatDate(item.created_at)} · {item.score}/{item.total}</Text>
      </View>
      <Badge label={`${item.percent}%`} tone={item.percent >= 80 ? "success" : item.percent >= 50 ? "warning" : "error"} />
      <Icon name="chevron-right" size={22} color={colors.muted} />
    </Pressable>
  );
}

function Tile({ label, value, icon, testID }: { label: string; value: string; icon: any; testID: string }) {
  const styles = useStyles();
  const { colors } = useTheme();
  return (
    <View style={styles.tile} testID={testID}>
      <Icon name={icon} size={22} color={colors.brandSecondary} />
      <Text style={styles.tileValue}>{value}</Text>
      <Text style={styles.tileLabel}>{label}</Text>
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  root: { flex: 1, backgroundColor: colors.surface },
  header: { paddingHorizontal: spacing.lg, paddingBottom: spacing.md, borderBottomWidth: 1, borderBottomColor: colors.border },
  title: { fontFamily: fonts.display, fontWeight: "700", fontSize: 26, color: colors.onSurface },
  grid: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm },
  tile: { flexBasis: "47%", flexGrow: 1, padding: spacing.lg, borderRadius: radius.md, borderWidth: 2, borderBottomWidth: 4, borderColor: colors.border, gap: 2 },
  tileValue: { fontFamily: fonts.display, fontWeight: "700", fontSize: 28, color: colors.onSurface },
  tileLabel: { fontFamily: fonts.text, fontWeight: "700", fontSize: 12, color: colors.muted },
  section: { fontFamily: fonts.display, fontWeight: "600", fontSize: 20, color: colors.onSurface, marginTop: spacing.sm },
  card: { padding: spacing.lg, borderRadius: radius.md, backgroundColor: colors.surfaceSecondary, gap: spacing.sm },
  cardTitle: { fontFamily: fonts.display, fontWeight: "600", fontSize: 16, color: colors.onSurface },
  cardMeta: { fontFamily: fonts.text, fontSize: 13, color: colors.muted },
  barRow: { flexDirection: "row", alignItems: "center", gap: spacing.sm },
  barLabel: { width: 64, fontFamily: fonts.text, fontWeight: "700", fontSize: 12, color: colors.muted },
  barVal: { width: 44, textAlign: "right", fontFamily: fonts.text, fontWeight: "800", fontSize: 12, color: colors.onSurfaceSecondary },
  emptyText: { fontFamily: fonts.text, fontSize: 14, color: colors.muted },
  mistake: { flexDirection: "row", gap: spacing.sm, alignItems: "center", padding: spacing.md, borderRadius: radius.sm, backgroundColor: colors.errorSoft },
  mistakeText: { flex: 1, fontFamily: fonts.text, fontSize: 14, color: colors.onSurface },
  hist: { flexDirection: "row", alignItems: "center", gap: spacing.md, padding: spacing.lg, borderRadius: radius.md, borderWidth: 2, borderColor: colors.border },
}));
