import { useQuery } from "@tanstack/react-query";
import * as Linking from "expo-linking";
import { useLocalSearchParams, useRouter } from "expo-router";
import { useEffect, useState } from "react";
import { ScrollView, Share, StyleProp, Text, TextStyle, View } from "react-native";
import Animated, { BounceIn, FadeInDown, ZoomIn } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api } from "@/src/api";
import { Button, Container, haptic, Icon, StateView } from "@/src/components/ui";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

function CountUp({ value, style }: { value: number; style: StyleProp<TextStyle> }) {
  const [n, setN] = useState(0);
  useEffect(() => {
    const start = Date.now();
    const id = setInterval(() => {
      const t = Math.min(1, (Date.now() - start) / 900);
      setN(Math.round(value * (1 - Math.pow(1 - t, 3))));
      if (t >= 1) {
        clearInterval(id);
        haptic(value >= 50 ? "success" : "error");
      }
    }, 30);
    return () => clearInterval(id);
  }, [value]);
  return <Text style={style} testID="results-percent">{n}%</Text>;
}

type Attempt = {
  id: string; course_id: string | null; course_title: string; score: number; total: number; percent: number;
  mode: "course" | "exam" | "review" | "challenge" | "path" | "path_exam"; theme_id?: string | null; challenge_code?: string | null;
  path_passed?: boolean | null;
  details: { question_id: string; prompt: string; correct: boolean; selected: number[]; options: { text: string; correct: boolean }[]; explanation: string }[];
};

const retryHref = (a: Attempt) =>
  a.mode === "path" ? `/quiz/path?course=${a.course_id}`
  : a.mode === "path_exam" ? `/quiz/path_exam?theme=${a.theme_id}`
  : a.mode === "exam" ? `/quiz/exam?theme=${a.theme_id}`
  : a.mode === "review" ? "/quiz/review"
  : a.mode === "challenge" ? `/quiz/challenge?code=${a.challenge_code}`
  : `/quiz/${a.course_id}`;

export default function Results() {
  const { attemptId } = useLocalSearchParams<{ attemptId: string }>();
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const styles = useStyles();
  const q = useQuery({ queryKey: ["attempt", attemptId], queryFn: () => api<Attempt>(`/attempts/${attemptId}`) });
  const a = q.data;
  const [sharing, setSharing] = useState(false);
  const [shareErr, setShareErr] = useState<string | null>(null);

  const shareChallenge = async () => {
    if (!a) return;
    setSharing(true);
    setShareErr(null);
    try {
      const { code } = await api<{ code: string }>("/challenges", { method: "POST", body: { attempt_id: a.id } });
      const link = Linking.createURL(`/challenge/${code}`);
      await Share.share({
        message: `Défi Binôme ! J’ai fait ${a.score}/${a.total} sur « ${a.course_title} » dans Un Binôme Indissociable. Feras-tu mieux ?\nCode du défi : ${code}\n${link}`,
      }).catch(() => null);
      router.push(`/challenge/${code}`);
    } catch (e) {
      setShareErr((e as Error).message);
    } finally {
      setSharing(false);
    }
  };
  const tone = !a ? colors.brandPrimary : a.percent >= 80 ? colors.success : a.percent >= 50 ? colors.warning : colors.error;
  const message = !a ? "" : a.percent >= 80 ? "Excellent travail !" : a.percent >= 50 ? "Bien joué, continuez !" : "On révise et on recommence !";

  return (
    <View style={styles.root} testID="results-screen">
      <ScrollView contentContainerStyle={{ padding: spacing.lg, paddingTop: insets.top + spacing.xl, paddingBottom: spacing.xl }}>
        <Container style={{ gap: spacing.lg }}>
          <StateView loading={q.isLoading} error={q.error} onRetry={q.refetch} />
          {a ? (
            <>
              <Animated.View entering={ZoomIn.springify().damping(12)} style={[styles.scoreCard, { borderColor: tone }]}>
                <Animated.View entering={BounceIn.delay(250)}>
                  <Icon name={a.percent >= 80 ? "trophy" : a.percent >= 50 ? "medal" : "dumbbell"} size={52} color={tone} />
                </Animated.View>
                <CountUp value={a.percent} style={[styles.pct, { color: tone }]} />
                <Animated.Text entering={FadeInDown.delay(500)} style={styles.msg}>{message}</Animated.Text>
                <Text style={styles.sub} testID="results-score">{a.score} bonne{a.score > 1 ? "s" : ""} réponse{a.score > 1 ? "s" : ""} sur {a.total}</Text>
                <Text style={styles.course} numberOfLines={2}>{a.course_title}</Text>
                {a.mode === "path" || a.mode === "path_exam" ? (
                  <Animated.View entering={FadeInDown.delay(700)} style={[styles.pathBadge, { backgroundColor: a.path_passed ? colors.successSoft : colors.errorSoft }]} testID="results-path-status">
                    <Icon name={a.path_passed ? "check-decagram" : "heart-broken"} size={20} color={a.path_passed ? colors.successDeep : colors.error} />
                    <Text style={[styles.pathText, { color: a.path_passed ? colors.successDeep : colors.error }]}>
                      {a.path_passed ? "Épreuve validée : étape suivante débloquée !" : "Non validé (moins de 80 %) · −1 cœur"}
                    </Text>
                  </Animated.View>
                ) : null}
              </Animated.View>

              <Text style={styles.section}>Correction détaillée</Text>
              {a.details.map((d, i) => (
                <Animated.View key={d.question_id} entering={FadeInDown.delay(600 + i * 90)} style={[styles.item, { borderLeftColor: d.correct ? colors.success : colors.error }]} testID={`results-detail-${i}`}>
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
                </Animated.View>
              ))}
            </>
          ) : null}
        </Container>
      </ScrollView>
      {a ? (
        <View style={[styles.cta, { paddingBottom: insets.bottom + spacing.lg }]}>
          <Container style={{ gap: spacing.md }}>
            {shareErr ? <Text style={styles.shareErr} testID="results-share-error">{shareErr}</Text> : null}
            {a.mode === "challenge" && a.challenge_code ? (
              <Button label="Voir le classement du défi" variant="secondary" icon="podium" onPress={() => router.dismissTo(`/challenge/${a.challenge_code}`)} testID="results-leaderboard-button" />
            ) : a.mode !== "review" && a.mode !== "path" && a.mode !== "path_exam" ? (
              <Button label="Défier un binôme" variant="secondary" icon="sword-cross" onPress={shareChallenge} loading={sharing} testID="results-challenge-button" />
            ) : null}
            <View style={{ flexDirection: "row", gap: spacing.md }}>
              <Button label="Recommencer" variant="outline" icon="refresh" onPress={() => router.replace(retryHref(a) as any)} testID="results-retry-button" style={{ flex: 1, paddingHorizontal: spacing.md }} />
              <Button label="Terminer" onPress={() => (a.mode === "path" || a.mode === "path_exam") && a.theme_id ? router.dismissTo({ pathname: "/path/level/[themeId]", params: { themeId: a.theme_id } }) : router.replace("/(tabs)")} testID="results-done-button" style={{ flex: 1, paddingHorizontal: spacing.md }} />
            </View>
          </Container>
        </View>
      ) : null}
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  root: { flex: 1, backgroundColor: colors.surface },
  shareErr: { fontFamily: fonts.text, fontWeight: "700", fontSize: 13, color: colors.error, textAlign: "center" },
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
  pathBadge: { flexDirection: "row", alignItems: "center", gap: spacing.sm, paddingHorizontal: spacing.md, paddingVertical: spacing.sm, borderRadius: radius.pill, marginTop: spacing.sm },
  pathText: { fontFamily: fonts.text, fontWeight: "800", fontSize: 13 },
}));
