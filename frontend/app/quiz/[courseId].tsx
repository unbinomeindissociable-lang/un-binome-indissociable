import { useQueryClient } from "@tanstack/react-query";
import { useLocalSearchParams, useRouter } from "expo-router";
import { useEffect, useState } from "react";
import { Pressable, ScrollView, Text, View } from "react-native";
import Animated, { FadeIn, FadeInRight, SlideInDown, SlideInRight, ZoomIn } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, ApiError, ContentItem } from "@/src/api";
import { NoHearts } from "@/src/components/hearts";
import { showInterstitialEvery } from "@/src/ads";
import { AnimatedProgress, QuizOption, ScorePill } from "@/src/components/quiz-option";
import { Button, Container, haptic, Icon, StateView } from "@/src/components/ui";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

const CHEERS = ["Bonne réponse !", "Excellent !", "Parfait !", "Bien vu !", "Bravo !"];

type Feedback = { correct: boolean; correct_indices: number[]; explanation: string };

export default function Quiz() {
  const { courseId, theme, code, course, spec } = useLocalSearchParams<{ courseId: string; theme?: string; code?: string; course?: string; spec?: string }>();
  const router = useRouter();
  const qc = useQueryClient();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const styles = useStyles();
  const [attempt, setAttempt] = useState<{ attempt_id: string; course_title: string; mode: string; time_limit?: number | null; questions: ContentItem[] } | null>(null);
  const [loadErr, setLoadErr] = useState<Error | null>(null);
  const [idx, setIdx] = useState(0);
  const [selected, setSelected] = useState<number[]>([]);
  const [feedback, setFeedback] = useState<Feedback | null>(null);
  const [good, setGood] = useState(0);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [remaining, setRemaining] = useState<number | null>(null);
  const [deadline, setDeadline] = useState<number | null>(null);
  const [confirmClose, setConfirmClose] = useState(false);

  const start = () => {
    setLoadErr(null);
    setAttempt(null);
    const body =
      courseId === "path" ? { mode: "path", course_id: course }
      : courseId === "path_exam" ? { mode: "path_exam", theme_id: theme }
      : courseId === "exam" ? (spec ? { mode: "exam", specialty_id: spec } : { mode: "exam", theme_id: theme })
      : courseId === "review" ? { mode: "review" }
      : courseId === "challenge" ? { mode: "challenge", challenge_code: code }
      : { mode: "course", course_id: courseId };
    api("/attempts", { method: "POST", body })
      .then((a) => {
        if (a.mode === "path" || a.mode === "path_exam") {
          qc.invalidateQueries({ queryKey: ["me", "hearts"] });
          qc.invalidateQueries({ queryKey: ["me", "path"] });
        }
        setAttempt(a);
        setIdx(0); setSelected([]); setFeedback(null); setGood(0);
        setRemaining(a.time_limit ?? null);
        setDeadline(a.time_limit ? Date.now() + a.time_limit * 1000 : null);
      })
      .catch(setLoadErr);
  };
  useEffect(start, [courseId, theme, code, course, spec]);

  const finishAttempt = async (attemptId: string) => {
    setBusy(true);
    try {
      await api(`/attempts/${attemptId}/finish`, { method: "POST" });
      qc.invalidateQueries({ queryKey: ["me"] });
      qc.invalidateQueries({ queryKey: ["tree"] });
      qc.invalidateQueries({ queryKey: ["challenge"] });
      await showInterstitialEvery(2);
      router.replace(`/results/${attemptId}`);
    } catch (e) {
      setErr((e as Error).message);
      setBusy(false);
    }
  };

  const timed = remaining !== null;
  const isExam = attempt?.mode === "exam" || attempt?.mode === "path_exam";
  useEffect(() => {
    if (!deadline) return;
    // computed from a wall-clock deadline so time keeps running while the app is in background
    const tick = () => setRemaining(Math.max(0, Math.round((deadline - Date.now()) / 1000)));
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, [deadline]);
  useEffect(() => {
    if (remaining === 0 && attempt) finishAttempt(attempt.attempt_id);
  }, [remaining]); // eslint-disable-line react-hooks/exhaustive-deps

  const close = () => {
    if ((isExam || attempt?.mode === "path") && !confirmClose) {
      setConfirmClose(true);
      setTimeout(() => setConfirmClose(false), 3000);
      return;
    }
    if (router.canGoBack()) router.back();
    else router.replace("/(tabs)");
  };

  if (!attempt && loadErr instanceof ApiError && loadErr.info?.code === "no_hearts")
    return (
      <View style={[styles.root, { paddingTop: insets.top + spacing.xl }]}>
        <NoHearts nextIn={loadErr.info.next_in} onRetry={start} />
        <Button label="Retour" variant="outline" onPress={close} style={{ margin: spacing.lg }} testID="quiz-error-back" />
      </View>
    );
  if (!attempt)
    return (
      <View style={[styles.root, { paddingTop: insets.top + spacing.xl }]}>
        <StateView loading={!loadErr} error={loadErr} onRetry={start} />
        {loadErr ? <Button label="Retour" variant="outline" onPress={close} style={{ margin: spacing.lg }} testID="quiz-error-back" /> : null}
      </View>
    );

  const q = attempt.questions[idx];
  const total = attempt.questions.length;
  const multiple = !!q.multiple;

  const toggle = (i: number) => {
    if (feedback) return;
    haptic("light");
    setSelected((s) => (multiple ? (s.includes(i) ? s.filter((x) => x !== i) : [...s, i]) : [i]));
  };

  const check = async () => {
    setBusy(true);
    setErr(null);
    haptic("medium");
    try {
      const f = await api<Feedback>(`/attempts/${attempt.attempt_id}/answer`, { method: "POST", body: { question_id: q.id, selected } });
      if (isExam) {
        if (f.correct) setGood((g) => g + 1);
        setBusy(false);
        if (idx + 1 < total) {
          setIdx(idx + 1);
          setSelected([]);
        } else await finishAttempt(attempt.attempt_id);
        return;
      }
      setFeedback(f);
      if (f.correct) setGood((g) => g + 1);
      haptic(f.correct ? "success" : "error");
    } catch (e) {
      if ((e as Error).message === "Temps écoulé") return finishAttempt(attempt.attempt_id);
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const next = async () => {
    if (idx + 1 < total) {
      setIdx(idx + 1);
      setSelected([]);
      setFeedback(null);
      return;
    }
    await finishAttempt(attempt.attempt_id);
  };

  const mm = remaining !== null ? `${String(Math.floor(remaining / 60)).padStart(2, "0")}:${String(remaining % 60).padStart(2, "0")}` : "";

  const tileState = (i: number) => {
    if (!feedback) return selected.includes(i) ? "selected" : "idle";
    if (feedback.correct_indices.includes(i)) return selected.includes(i) ? "correct" : "missed";
    if (selected.includes(i)) return "wrong";
    return "idle";
  };

  return (
    <View style={styles.root} testID="quiz-screen">
      <View style={[styles.top, { paddingTop: insets.top + spacing.sm }]}>
        <Container style={styles.topRow}>
          <Pressable testID="quiz-close-button" onPress={close} style={styles.close} hitSlop={8}>
            <Icon name="close" size={26} color={colors.muted} />
          </Pressable>
          <AnimatedProgress value={(100 * (idx + (feedback ? 1 : 0))) / total} testID="quiz-progress" />
          {timed ? (
            <View style={[styles.timer, (remaining ?? 0) < 120 && { backgroundColor: colors.errorSoft }]} testID="quiz-timer">
              <Icon name="timer-outline" size={18} color={(remaining ?? 0) < 120 ? colors.error : colors.brandPrimary} />
              <Text style={[styles.timerText, (remaining ?? 0) < 120 && { color: colors.error }]}>{mm}</Text>
            </View>
          ) : (
            <ScorePill value={good} />
          )}
        </Container>
      </View>

      <ScrollView contentContainerStyle={{ padding: spacing.lg, paddingBottom: spacing.xl }}>
        <Container style={{ gap: spacing.lg }}>
          {confirmClose ? <Text style={styles.err} testID="quiz-confirm-close">{attempt.mode === "path" ? "Touchez × à nouveau pour quitter : le cœur engagé sera perdu." : "Touchez × à nouveau pour quitter l’examen (vos réponses seront perdues)."}</Text> : null}
          <Animated.View key={q.id} entering={SlideInRight.springify().damping(18)} style={{ gap: spacing.sm }}>
            <Text style={styles.instr}>
              Question {idx + 1}/{total} · {multiple ? "Plusieurs réponses possibles" : "Une seule réponse"}
            </Text>
            <Text style={styles.prompt} testID="quiz-prompt">{q.prompt?.replace(/ ([?!:;])/g, "\u00a0$1")}</Text>
          </Animated.View>
          <View style={{ gap: spacing.md }} key={`opts-${q.id}`}>
            {(q.options ?? []).map((o, i) => (
              <QuizOption key={i} index={i} text={o.text} state={tileState(i)} multiple={multiple} locked={!!feedback} onPress={() => toggle(i)} />
            ))}
          </View>
          {err ? <Text style={styles.err} testID="quiz-error">{err}</Text> : null}
        </Container>
      </ScrollView>

      <View style={[styles.bottom, feedback && { backgroundColor: feedback.correct ? colors.successSoft : colors.errorSoft, borderTopColor: feedback.correct ? colors.success : colors.error }, { paddingBottom: insets.bottom + spacing.lg }]}>
        <Container style={{ gap: spacing.md }}>
          {feedback ? (
            <Animated.View entering={SlideInDown.springify().damping(14).stiffness(140)} testID="quiz-feedback" style={{ gap: spacing.xs }}>
              <View style={{ flexDirection: "row", alignItems: "center", gap: spacing.sm }}>
                <Animated.View entering={ZoomIn.delay(120).springify().damping(7)}>
                  <Icon name={feedback.correct ? "check-decagram" : "alert-octagon"} size={32} color={feedback.correct ? colors.successDeep : colors.error} />
                </Animated.View>
                <Animated.Text entering={FadeInRight.delay(160)} style={[styles.fbTitle, { color: feedback.correct ? colors.successDeep : colors.error }]} testID="quiz-feedback-title">
                  {feedback.correct ? CHEERS[idx % CHEERS.length] : "Pas tout à fait…"}
                </Animated.Text>
              </View>
              {!feedback.correct ? (
                <Animated.Text entering={FadeIn.delay(240)} style={styles.fbText}>
                  Réponse{feedback.correct_indices.length > 1 ? "s" : ""} attendue{feedback.correct_indices.length > 1 ? "s" : ""} : {feedback.correct_indices.map((i) => q.options?.[i]?.text).join(" ; ")}
                </Animated.Text>
              ) : null}
              {feedback.explanation ? <Animated.Text entering={FadeIn.delay(320)} style={styles.fbText} testID="quiz-explanation">{feedback.explanation}</Animated.Text> : null}
            </Animated.View>
          ) : null}
          {feedback ? (
            <Button label={idx + 1 < total ? "Continuer" : "Voir mes résultats"} variant={feedback.correct ? "success" : "danger"} onPress={next} loading={busy} testID="quiz-continue-button" />
          ) : (
            <Button label={isExam ? (idx + 1 < total ? "Valider et suivante" : "Terminer l’examen") : "Vérifier"} onPress={check} disabled={selected.length === 0} loading={busy} testID="quiz-check-button" />
          )}
        </Container>
      </View>
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  root: { flex: 1, backgroundColor: colors.surface },
  top: { paddingHorizontal: spacing.lg, paddingBottom: spacing.md },
  topRow: { flexDirection: "row", alignItems: "center", gap: spacing.md },
  close: { width: 44, height: 44, alignItems: "center", justifyContent: "center" },
  timer: { flexDirection: "row", alignItems: "center", gap: 4, height: 34, paddingHorizontal: spacing.sm, borderRadius: radius.pill, backgroundColor: colors.brandTertiary },
  timerText: { fontFamily: fonts.display, fontWeight: "700", fontSize: 16, color: colors.brandPrimary },
  instr: { fontFamily: fonts.text, fontWeight: "800", fontSize: 13, color: colors.muted, textTransform: "uppercase", letterSpacing: 0.5 },
  prompt: { fontFamily: fonts.display, fontWeight: "600", fontSize: 23, lineHeight: 30, color: colors.onSurface },
  opt: { flexDirection: "row", alignItems: "center", gap: spacing.md, minHeight: 60, padding: spacing.lg, borderRadius: radius.md, borderWidth: 2, borderBottomWidth: 4 },
  mark: { width: 28, height: 28, borderWidth: 2, alignItems: "center", justifyContent: "center" },
  optText: { flex: 1, fontFamily: fonts.text, fontWeight: "700", fontSize: 16, lineHeight: 22 },
  missed: { fontFamily: fonts.text, fontWeight: "800", fontSize: 12, color: colors.successDeep, textTransform: "uppercase" },
  err: { fontFamily: fonts.text, fontWeight: "700", color: colors.error },
  bottom: { paddingHorizontal: spacing.lg, paddingTop: spacing.lg, borderTopWidth: 2, borderTopColor: colors.border, backgroundColor: colors.surface },
  fbTitle: { fontFamily: fonts.display, fontWeight: "700", fontSize: 22 },
  fbText: { fontFamily: fonts.text, fontSize: 15, lineHeight: 22, color: colors.onSurface },
}));
