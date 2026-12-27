import { useQuery } from "@tanstack/react-query";
import { useLocalSearchParams, useRouter } from "expo-router";
import { useEffect, useRef, useState } from "react";
import { ScrollView, Text, View } from "react-native";
import Animated, { FadeInRight, FadeInDown } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, ContentItem, Schema } from "@/src/api";
import { Button, Container, Icon, IconName, ScreenHeader, StateView } from "@/src/components/ui";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";
import { storage } from "@/src/utils/storage";

const fmt = (ms: number) => {
  const s = Math.floor(ms / 1000);
  return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
};

/** Guided manoeuvre: full-screen, one step at a time, with a stopwatch and the learner's best time. */
export default function ManoeuvreScreen() {
  const { courseId, i } = useLocalSearchParams<{ courseId: string; i?: string }>();
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const styles = useStyles();
  const course = useQuery({ queryKey: ["content", "courses", courseId], retry: false, queryFn: () => api<ContentItem>(`/content/courses/${courseId}`) });
  const schema: Schema | null | undefined = i === "main" || i == null ? course.data?.schema : course.data?.schemas?.[Number(i)];

  const [step, setStep] = useState(-1); // -1 = preparation, n = finished
  const [startAt, setStartAt] = useState<number | null>(null);
  const [now, setNow] = useState(Date.now());
  const [total, setTotal] = useState<number | null>(null);
  const [best, setBest] = useState<number | null>(null);
  const [isRecord, setIsRecord] = useState(false);
  const bestKey = `man_best_${courseId}_${i ?? "main"}`;
  const tick = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    storage.getItem(bestKey, 0).then((v) => setBest(v || null));
  }, [bestKey]);
  useEffect(() => {
    if (startAt == null || total != null) return;
    tick.current = setInterval(() => setNow(Date.now()), 250);
    return () => {
      if (tick.current) clearInterval(tick.current);
    };
  }, [startAt, total]);

  const back = () => (router.canGoBack() ? router.back() : router.replace(`/course/${courseId}`));
  if (!schema) {
    return (
      <View style={styles.root}>
        <ScreenHeader title="Mode manœuvre" onBack={back} />
        <StateView loading={course.isLoading} error={course.error} empty={!course.isLoading} emptyText="Manœuvre introuvable." />
      </View>
    );
  }

  const steps = schema.etapes;
  const elapsed = total ?? (startAt ? now - startAt : 0);
  const begin = () => {
    setStartAt(Date.now());
    setNow(Date.now());
    setTotal(null);
    setStep(0);
  };
  const next = async () => {
    if (step + 1 < steps.length) return setStep(step + 1);
    const t = Date.now() - (startAt ?? Date.now());
    setTotal(t);
    setStep(steps.length);
    setIsRecord(!best || t < best);
    if (!best || t < best) {
      setBest(t);
      await storage.setItem(bestKey, t);
    }
  };

  const s = steps[step];
  return (
    <View style={styles.root} testID="manoeuvre-screen">
      <ScreenHeader title={schema.titre} subtitle={`Mode manœuvre · ${course.data?.title ?? ""}`} onBack={back} />
      <View style={styles.topbar}>
        <View style={styles.progress}>
          <View style={[styles.progressFill, { width: `${(Math.max(0, Math.min(step, steps.length)) / steps.length) * 100}%` }]} />
        </View>
        <View style={styles.chrono} testID="manoeuvre-timer">
          <Icon name="timer-outline" size={18} color={colors.brandPrimary} />
          <Text style={styles.chronoText}>{fmt(elapsed)}</Text>
        </View>
      </View>
      <ScrollView contentContainerStyle={{ padding: spacing.lg, paddingBottom: insets.bottom + 140, flexGrow: 1 }}>
        <Container style={{ gap: spacing.lg, flexGrow: 1 }}>
          {step === -1 ? (
            <Animated.View entering={FadeInDown.springify()} style={{ gap: spacing.lg }} testID="manoeuvre-prep">
              <Text style={styles.h}>Préparez-vous</Text>
              <Text style={styles.p}>{steps.length} étapes à enchaîner dans l’ordre. Le chrono démarre à la première étape : visualisez ou mimez chaque geste avant de passer à la suite.</Text>
              {schema.materiel?.length ? (
                <View style={styles.box}>
                  <Text style={styles.boxTitle}>Matériel à réunir</Text>
                  {schema.materiel.map((m, k) => (
                    <View key={k} style={styles.row}><Icon name="checkbox-marked-circle-outline" size={20} color={colors.success} /><Text style={styles.rowText}>{m}</Text></View>
                  ))}
                </View>
              ) : null}
              {schema.roles?.length ? (
                <View style={styles.box}>
                  <Text style={styles.boxTitle}>Qui fait quoi</Text>
                  {schema.roles.map((r, k) => (
                    <View key={k} style={styles.row}><Icon name="account-hard-hat" size={20} color={colors.brandSecondary} /><Text style={styles.rowText}>{r}</Text></View>
                  ))}
                </View>
              ) : null}
              {best ? <Text style={styles.best} testID="manoeuvre-best">Votre meilleur temps : {fmt(best)}</Text> : null}
            </Animated.View>
          ) : s ? (
            <Animated.View key={step} entering={FadeInRight.springify()} style={styles.stepCard} testID={`manoeuvre-step-${step + 1}`}>
              <Text style={styles.stepCount}>Étape {step + 1} / {steps.length}</Text>
              <View style={styles.bigIcon}>
                {s.icone ? <Icon name={s.icone as IconName} size={64} color={colors.onBrandPrimary} /> : <Text style={styles.bigNum}>{step + 1}</Text>}
              </View>
              <Text style={styles.stepTitle}>{s.titre}</Text>
              {s.detail ? <Text style={styles.stepDetail}>{s.detail}</Text> : null}
              {steps[step + 1] ? <Text style={styles.nextHint}>Ensuite : {steps[step + 1].titre}</Text> : null}
            </Animated.View>
          ) : (
            <Animated.View entering={FadeInDown.springify()} style={{ gap: spacing.lg }} testID="manoeuvre-done">
              <View style={styles.doneHead}>
                <Icon name="check-decagram" size={56} color={colors.success} />
                <Text style={styles.h}>Manœuvre terminée</Text>
                <Text style={styles.doneTime} testID="manoeuvre-total">{fmt(total ?? 0)}</Text>
                {isRecord ? <Text style={styles.best}>Nouveau meilleur temps !</Text> : best ? <Text style={styles.best}>Meilleur temps : {fmt(best)}</Text> : null}
              </View>
              {schema.vigilance?.length ? (
                <View style={[styles.box, { backgroundColor: colors.warningSoft }]}>
                  <Text style={styles.boxTitle}>Avez-vous respecté ces points ?</Text>
                  {schema.vigilance.map((v, k) => (
                    <View key={k} style={styles.row}><Icon name="alert" size={20} color={colors.warning} /><Text style={styles.rowText}>{v}</Text></View>
                  ))}
                </View>
              ) : null}
            </Animated.View>
          )}
        </Container>
      </ScrollView>
      <View style={[styles.footer, { paddingBottom: insets.bottom + spacing.md }]}>
        <Container style={{ flexDirection: "row", gap: spacing.md }}>
          {step === -1 ? (
            <View style={{ flex: 1 }}><Button label="Démarrer la manœuvre" icon="play" onPress={begin} testID="manoeuvre-start" /></View>
          ) : step < steps.length ? (
            <>
              <View style={{ flex: 1 }}>
                <Button label="Précédente" variant="outline" onPress={() => setStep(Math.max(0, step - 1))} disabled={step === 0} testID="manoeuvre-prev" />
              </View>
              <View style={{ flex: 1.4 }}>
                <Button label={step + 1 < steps.length ? "Suivante" : "Terminer"} icon={step + 1 < steps.length ? "arrow-right" : "flag-checkered"} onPress={next} testID="manoeuvre-next" />
              </View>
            </>
          ) : (
            <>
              <View style={{ flex: 1 }}><Button label="Retour" variant="outline" onPress={back} testID="manoeuvre-back" /></View>
              <View style={{ flex: 1 }}><Button label="Recommencer" icon="restart" onPress={begin} testID="manoeuvre-restart" /></View>
            </>
          )}
        </Container>
      </View>
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  root: { flex: 1, backgroundColor: colors.surface },
  topbar: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingVertical: spacing.sm },
  progress: { flex: 1, height: 10, borderRadius: radius.pill, backgroundColor: colors.surfaceSecondary, overflow: "hidden" },
  progressFill: { height: "100%", borderRadius: radius.pill, backgroundColor: colors.success },
  chrono: { flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: spacing.md, height: 36, borderRadius: radius.pill, backgroundColor: colors.brandTertiary },
  chronoText: { fontFamily: fonts.display, fontWeight: "700", fontSize: 16, color: colors.brandPrimary, fontVariant: ["tabular-nums"] },
  h: { fontFamily: fonts.display, fontWeight: "700", fontSize: 24, color: colors.onSurface },
  p: { fontFamily: fonts.text, fontSize: 16, lineHeight: 24, color: colors.onSurfaceSecondary },
  box: { padding: spacing.lg, borderRadius: radius.md, backgroundColor: colors.surfaceSecondary, gap: spacing.sm },
  boxTitle: { fontFamily: fonts.text, fontWeight: "800", fontSize: 15, color: colors.onSurface, marginBottom: 2 },
  row: { flexDirection: "row", alignItems: "flex-start", gap: spacing.sm },
  rowText: { flex: 1, fontFamily: fonts.text, fontSize: 15, lineHeight: 22, color: colors.onSurface },
  best: { fontFamily: fonts.text, fontWeight: "800", fontSize: 15, color: colors.success, textAlign: "center" },
  stepCard: { flexGrow: 1, alignItems: "center", justifyContent: "center", gap: spacing.lg, paddingVertical: spacing.xl },
  stepCount: { fontFamily: fonts.text, fontWeight: "800", fontSize: 14, color: colors.brandSecondary, textTransform: "uppercase" },
  bigNum: { fontFamily: fonts.display, fontWeight: "700", fontSize: 56, color: colors.onBrandPrimary },
  bigIcon: { width: 128, height: 128, borderRadius: 64, alignItems: "center", justifyContent: "center", backgroundColor: colors.brandPrimary, borderBottomWidth: 6, borderBottomColor: colors.brandPrimaryDeep },
  stepTitle: { fontFamily: fonts.display, fontWeight: "700", fontSize: 26, lineHeight: 32, color: colors.onSurface, textAlign: "center" },
  stepDetail: { fontFamily: fonts.text, fontSize: 18, lineHeight: 27, color: colors.onSurfaceSecondary, textAlign: "center" },
  nextHint: { fontFamily: fonts.text, fontWeight: "700", fontSize: 14, color: colors.onSurfaceTertiary, textAlign: "center" },
  doneHead: { alignItems: "center", gap: spacing.sm, paddingTop: spacing.xl },
  doneTime: { fontFamily: fonts.display, fontWeight: "700", fontSize: 44, color: colors.brandPrimary, fontVariant: ["tabular-nums"] },
  footer: { position: "absolute", left: 0, right: 0, bottom: 0, paddingHorizontal: spacing.lg, paddingTop: spacing.md, backgroundColor: colors.surface, borderTopWidth: 1, borderTopColor: colors.border },
}));
