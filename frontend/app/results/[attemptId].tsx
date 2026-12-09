import { useQuery } from "@tanstack/react-query";
import { useLocalSearchParams, useRouter } from "expo-router";
import { ScrollView, Text, View } from "react-native";
import Animated, { ZoomIn } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api } from "@/src/api";
import { Button, Container, Icon, StateView } from "@/src/components/ui";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

type Attempt = {
  id: string; course_id: string; course_title: string; score: number; total: number; percent: number;
  details: { question_id: string; prompt: string; correct: boolean; selected: number[]; options: { text: string; correct: boolean }[]; explanation: string }[];
};

export default function Results() {
  const { attemptId } = useLocalSearchParams<{ attemptId: string }>();
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const styles = useStyles();
  const q = useQuery({ queryKey: ["attempt", attemptId], queryFn: () => api<Attempt>(`/attempts/${attemptId}`) });
  const a = q.data;
  const tone = !a ? colors.brandPrimary : a.percent >= 80 ? colors.success : a.percent >= 50 ? colors.warning : colors.error;
  const message = !a ? "" : a.percent >= 80 ? "Excellent travail !" : a.percent >= 50 ? "Bien joué, continuez !" : "On révise et on recommence !";

  return (
    <View style={styles.root} testID="results-screen">
      <ScrollView contentContainerStyle={{ padding: spacing.lg, paddingTop: insets.top + spacing.xl, paddingBottom: spacing.xl }}>
        <Container style={{ gap: spacing.lg }}>
          <StateView loading={q.isLoading} error={q.error} onRetry={q.refetch} />
          {a ? (
            <>
              <Animated.View entering={ZoomIn.springify()} style={[styles.scoreCard, { borderColor: tone }]}>
                <Icon name={a.percent >= 80 ? "trophy" : a.percent >= 50 ? "medal" : "dumbbell"} size={44} color={tone} />
                <Text style={[styles.pct, { color: tone }]} testID="results-percent">{a.percent}%</Text>
                <Text style={styles.msg}>{message}</Text>
                <Text style={styles.sub} testID="results-score">{a.score} bonne{a.score > 1 ? "s" : ""} réponse{a.score > 1 ? "s" : ""} sur {a.total}</Text>
                <Text style={styles.course} numberOfLines={2}>{a.course_title}</Text>
              </Animated.View>

              <Text style={styles.section}>Correction détaillée</Text>
              {a.details.map((d, i) => (
                <View key={d.question_id} style={[styles.item, { borderLeftColor: d.correct ? colors.success : colors.error }]} testID={`results-detail-${i}`}>
                  <View style={{ flexDirection: "row", gap: spacing.sm, alignItems: "flex-start" }}>
                    <Icon name={d.correct ? "check-circle" : "close-circle"} size={22} color={d.correct ? colors.success : colors.error} />
                    <Text style={styles.prompt}>{d.prompt}</Text>
                  </View>
                  {d.options.map((o, k) => {
                    const chosen = d.selected.includes(k);
                    if (!o.correct && !chosen) return null;
                    return (
                      <Text key={k} style={[styles.opt, { color: o.correct ? colors.successDeep : colors.error }]}>
                        {o.correct ? "✓" : "✗"} {o.text}{chosen ? " (votre choix)" : ""}
                      </Text>
                    );
                  })}
                  {d.explanation ? <Text style={styles.expl}>{d.explanation}</Text> : null}
                </View>
              ))}
            </>
          ) : null}
        </Container>
      </ScrollView>
      {a ? (
        <View style={[styles.cta, { paddingBottom: insets.bottom + spacing.lg }]}>
          <Container style={{ flexDirection: "row", gap: spacing.md }}>
            <Button label="Recommencer" variant="outline" icon="refresh" onPress={() => router.replace(`/quiz/${a.course_id}`)} testID="results-retry-button" style={{ flex: 1, paddingHorizontal: spacing.md }} />
            <Button label="Terminer" onPress={() => router.replace("/(tabs)")} testID="results-done-button" style={{ flex: 1, paddingHorizontal: spacing.md }} />
          </Container>
        </View>
      ) : null}
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  root: { flex: 1, backgroundColor: colors.surface },
  scoreCard: { alignItems: "center", padding: spacing.xl, borderRadius: radius.lg, borderWidth: 3, borderBottomWidth: 6, gap: spacing.xs },
  pct: { fontFamily: fonts.display, fontWeight: "700", fontSize: 64 },
  msg: { fontFamily: fonts.display, fontWeight: "600", fontSize: 22, color: colors.onSurface },
  sub: { fontFamily: fonts.text, fontWeight: "700", fontSize: 15, color: colors.muted },
  course: { fontFamily: fonts.text, fontSize: 14, color: colors.muted, textAlign: "center" },
  section: { fontFamily: fonts.display, fontWeight: "600", fontSize: 20, color: colors.onSurface },
  item: { padding: spacing.lg, borderRadius: radius.md, backgroundColor: colors.surfaceSecondary, borderLeftWidth: 4, gap: spacing.sm },
  prompt: { flex: 1, fontFamily: fonts.text, fontWeight: "800", fontSize: 15, color: colors.onSurface },
  opt: { fontFamily: fonts.text, fontWeight: "700", fontSize: 14, marginLeft: 30 },
  expl: { fontFamily: fonts.text, fontSize: 14, lineHeight: 20, color: colors.onSurfaceSecondary, marginLeft: 30, fontStyle: "italic" },
  cta: { paddingHorizontal: spacing.lg, paddingTop: spacing.md, borderTopWidth: 1, borderTopColor: colors.border, backgroundColor: colors.surface },
}));
