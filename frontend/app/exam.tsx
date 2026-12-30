import { useQueries, useQuery } from "@tanstack/react-query";
import { useRouter } from "expo-router";
import { useState } from "react";
import { Pressable, ScrollView, Text, View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { adsReady, rewardedReady, showRewarded } from "@/src/ads";
import { api, ContentItem } from "@/src/api";
import { Button, Container, Icon, ScreenHeader, StateView } from "@/src/components/ui";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";
import { storage } from "@/src/utils/storage";

/** Choose the PSE level for a timed 30-question mock exam. */
/** Badge of an exam card: the guide type (GTO / GDO / RTN) or the catalogue theme code (TOX, VEA, JSP…). */
const examBadge = (source?: string | null) => {
  const s = source ?? "";
  if (s === "GDO-FDF") return "GTO";
  if (s.startsWith("CAT-")) return s.split("-").pop() ?? "";
  return s.split("-")[0];
};

export default function ExamScreen() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const styles = useStyles();
  const specs = useQuery({ queryKey: ["content", "specialties"], queryFn: () => api<ContentItem[]>("/content/specialties") });
  const suap = specs.data?.find((s) => s.code === "SUAP");
  const others = (specs.data ?? []).filter((s) => s.code && s.code !== "SUAP");
  const themes = useQuery({
    queryKey: ["content", "themes", suap?.id],
    enabled: !!suap,
    queryFn: () => api<ContentItem[]>(`/content/themes?parent_id=${suap!.id}`),
  });
  const otherThemes = useQueries({
    queries: others.map((sp) => ({
      queryKey: ["content", "themes", sp.id],
      queryFn: () => api<ContentItem[]>(`/content/themes?parent_id=${sp.id}`),
    })),
  });

  const [locked, setLocked] = useState<string | null>(null);
  const [adMsg, setAdMsg] = useState<string | null>(null);
  const [watching, setWatching] = useState(false);

  // 1 free exam per day; extra exams are unlocked by a rewarded video (only where ads exist).
  // target = "theme=<id>" (one level / guide) or "spec=<id>" (every guide of a specialty)
  const startExam = async (target: string) => {
    setAdMsg(null);
    if (!adsReady()) return router.push(`/quiz/exam?${target}`);
    const today = new Date().toISOString().slice(0, 10);
    const used = await storage.getItem("exam_free_day", "");
    if (used !== today) {
      await storage.setItem("exam_free_day", today);
      return router.push(`/quiz/exam?${target}`);
    }
    setLocked(target);
  };

  const watchAndStart = async () => {
    if (!locked) return;
    if (!rewardedReady()) return setAdMsg("La vidéo n’est pas encore prête, réessayez dans quelques secondes.");
    setWatching(true);
    const earned = await showRewarded();
    setWatching(false);
    if (earned) {
      const id = locked;
      setLocked(null);
      router.push(`/quiz/exam?${id}`);
    } else setAdMsg("Regardez la vidéo jusqu’au bout pour débloquer l’examen.");
  };

  return (
    <View style={styles.root} testID="exam-screen">
      <ScreenHeader title="Examen blanc" subtitle="Toutes les catégories" onBack={() => (router.canGoBack() ? router.back() : router.replace("/(tabs)"))} />
      <ScrollView contentContainerStyle={{ padding: spacing.lg, paddingBottom: insets.bottom + spacing.xl }}>
        <Container style={{ gap: spacing.lg }}>
          <View style={styles.rules}>
            {[
              ["help-circle-outline", "Jusqu’à 30 questions tirées au hasard dans tout le niveau ou le guide"],
              ["timer-outline", "30 minutes chrono, l’examen se termine automatiquement"],
              ["eye-off-outline", "Correction détaillée uniquement à la fin"],
            ].map(([icon, text]) => (
              <View key={text} style={styles.rule}>
                <Icon name={icon as any} size={22} color={colors.brandSecondary} />
                <Text style={styles.ruleText}>{text}</Text>
              </View>
            ))}
          </View>
          <StateView loading={specs.isLoading || themes.isLoading} error={specs.error || themes.error} empty={!!themes.data && themes.data.length === 0} emptyText="Aucun niveau disponible." />
          {locked ? (
            <Animated.View entering={FadeInDown.springify()} style={styles.unlock} testID="exam-unlock-card">
              <Icon name="play-circle-outline" size={32} color={colors.brandPrimary} />
              <Text style={styles.unlockText}>Vous avez déjà passé votre examen gratuit aujourd’hui. Regardez une courte vidéo pour en débloquer un autre.</Text>
              {adMsg ? <Text style={styles.adMsg}>{adMsg}</Text> : null}
              <Button label="Regarder une vidéo" icon="play" onPress={watchAndStart} loading={watching} testID="exam-watch-ad-button" />
              <Button label="Plus tard" variant="outline" onPress={() => setLocked(null)} testID="exam-unlock-cancel" />
            </Animated.View>
          ) : null}
          <Text style={styles.section}>SUAP</Text>
          {(themes.data ?? []).filter((t) => (t.questions_count ?? 1) >= 5).map((t, i) => (
            <ExamCard key={t.id} i={i} alt={i % 2 === 1} badge={t.source === "GDO-SSUAP" ? "GDO" : (t.title ?? "").split(" — ")[0]} title={t.source === "GDO-SSUAP" ? "Secours et soins d’urgence aux personnes" : (t.title ?? "").split(" — ")[1] ?? t.title ?? ""}
              onPress={() => startExam(`theme=${t.id}`)} testID={`exam-start-${i + 1}`} />
          ))}
          {others.map((sp, k) => {
            const list = (otherThemes[k]?.data ?? []).filter((t) => (t.questions_count ?? 1) >= 5);
            const code = (sp.code ?? "").toLowerCase();
            if (!list.length) return null;
            return (
              <View key={sp.id} style={{ gap: spacing.lg }}>
                <Text style={styles.section}>{sp.title}</Text>
                {list.length > 1 ? (
                  <ExamCard i={0} fire badge={`${list.length} guides`} title={`${sp.title} complet · questions tirées de tous les guides`}
                    onPress={() => startExam(`spec=${sp.id}`)} testID={`exam-start-${code}-all`} />
                ) : null}
                {list.filter((t) => (t.questions_count ?? 1) >= 5).map((t, i) => (
                  <ExamCard key={t.id} i={i + 1} alt={i % 2 === 0} badge={examBadge(t.source)} title={t.title ?? ""}
                    onPress={() => startExam(`theme=${t.id}`)} testID={`exam-start-${code}-${i + 1}`} />
                ))}
              </View>
            );
          })}
        </Container>
      </ScrollView>
    </View>
  );
}

function ExamCard({ i, badge, title, onPress, testID, alt, fire }: { i: number; badge: string; title: string; onPress: () => void; testID: string; alt?: boolean; fire?: boolean }) {
  const styles = useStyles();
  const { colors } = useTheme();
  return (
    <Animated.View entering={FadeInDown.delay(i * 90).springify()}>
      <Pressable testID={testID} onPress={onPress} style={({ pressed }) => [styles.card, alt && styles.card2, fire && styles.cardFire, pressed && { transform: [{ translateY: 3 }] }]}>
        <View style={styles.badge}><Text style={styles.badgeText}>{badge}</Text></View>
        <Text style={styles.title}>{title}</Text>
        <View style={styles.go}>
          <Text style={styles.goText}>Commencer l’examen</Text>
          <Icon name="arrow-right" size={20} color={colors.onBrandPrimary} />
        </View>
      </Pressable>
    </Animated.View>
  );
}

const useStyles = makeStyles((colors) => ({
  section: { fontFamily: fonts.display, fontWeight: "700", fontSize: 18, color: colors.onSurface, marginTop: spacing.sm },
  cardFire: { backgroundColor: colors.brandPrimaryDeep, borderBottomColor: colors.error },
  root: { flex: 1, backgroundColor: colors.surface },
  unlock: { padding: spacing.lg, borderRadius: radius.lg, borderWidth: 2, borderColor: colors.brandPrimary, backgroundColor: colors.brandTertiary, gap: spacing.md, alignItems: "stretch" },
  unlockText: { fontFamily: fonts.text, fontWeight: "700", fontSize: 15, lineHeight: 22, color: colors.onBrandTertiary },
  adMsg: { fontFamily: fonts.text, fontWeight: "700", fontSize: 13, color: colors.error },
  rules: { padding: spacing.lg, borderRadius: radius.md, backgroundColor: colors.surfaceSecondary, gap: spacing.md },
  rule: { flexDirection: "row", alignItems: "center", gap: spacing.md },
  ruleText: { flex: 1, fontFamily: fonts.text, fontWeight: "700", fontSize: 14, color: colors.onSurfaceSecondary },
  card: { padding: spacing.xl, borderRadius: radius.lg, backgroundColor: colors.brandPrimary, gap: spacing.md, borderBottomWidth: 5, borderBottomColor: colors.brandPrimaryDeep },
  card2: { backgroundColor: colors.brandSecondary, borderBottomColor: colors.brandSecondaryDeep },
  badge: { alignSelf: "flex-start", backgroundColor: colors.surface, paddingHorizontal: spacing.md, paddingVertical: 4, borderRadius: radius.pill },
  badgeText: { fontFamily: fonts.display, fontWeight: "700", fontSize: 16, color: colors.brandPrimary },
  title: { fontFamily: fonts.display, fontWeight: "600", fontSize: 20, color: colors.onBrandPrimary },
  go: { flexDirection: "row", alignItems: "center", gap: spacing.sm },
  goText: { fontFamily: fonts.text, fontWeight: "800", fontSize: 15, color: colors.onBrandPrimary },
}));
