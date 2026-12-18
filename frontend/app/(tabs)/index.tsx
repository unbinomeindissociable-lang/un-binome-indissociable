import { useQuery } from "@tanstack/react-query";
import { useRouter } from "expo-router";
import { useCallback, useRef, useState } from "react";
import { Pressable, RefreshControl, ScrollView, Text, View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, ContentItem } from "@/src/api";
import { AdBanner } from "@/src/ads";
import { useAuth } from "@/src/auth";
import { LearningPath, PathLevel } from "@/src/components/learning-path";
import { Avatar, Container, Icon, StateView } from "@/src/components/ui";
import { specialtyIcon } from "@/src/constants";
import { usesNativeTabs } from "@/src/navigation";
import { CONTENT_MAX_WIDTH, fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

export type Stats = {
  attempts: number; questions_answered: number; correct_answers: number; accuracy: number;
  courses_completed: number; mistakes: number; to_review: number; streak_days: number;
  per_specialty: { id: string; title: string; code: string; total_courses: number; completed_courses: number; attempts: number; accuracy: number }[];
};
export type HistoryItem = { id: string; course_id: string | null; mode?: string; course_title: string; score: number; total: number; percent: number; created_at: string };

const CATEGORIES = [
  { code: "SUAP", label: "SUAP", active: true },
  { code: "INC", label: "INCENDIE", active: false },
  { code: "SR", label: "SR", active: false },
];

export default function Home() {
  const { user } = useAuth();
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const styles = useStyles();
  const bottomChrome = usesNativeTabs ? insets.bottom : 0;
  const [width, setWidth] = useState(0);
  const [toast, setToast] = useState<string | null>(null);
  const toastTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const scroll = useRef<ScrollView>(null);
  const pathTop = useRef(0);
  const scrolled = useRef(false);
  const onCurrentY = useCallback((y: number) => {
    if (scrolled.current) return;
    scrolled.current = true;
    setTimeout(() => scroll.current?.scrollTo({ y: Math.max(0, pathTop.current + y - 260), animated: true }), 300);
  }, []);
  const stats = useQuery({ queryKey: ["me", "stats"], queryFn: () => api<Stats>("/me/stats") });
  const path = useQuery({ queryKey: ["me", "path"], queryFn: () => api<{ levels: PathLevel[]; pass_percent: number }>("/me/path") });
  const suap = stats.data?.per_specialty.find((p) => p.code === "SUAP");
  const themes = useQuery({
    queryKey: ["content", "themes", suap?.id],
    queryFn: () => api<ContentItem[]>(`/content/themes?parent_id=${suap?.id}`),
    enabled: !!suap,
  });
  const s = stats.data;

  const onChapter = useCallback((id: string) => router.push(`/course/${id}`), [router]);
  const onExam = useCallback((id: string) => router.push({ pathname: "/quiz/[courseId]", params: { courseId: "exam", theme: id } }), [router]);
  const onLocked = useCallback((short: string) => {
    setToast(`${short} est verrouillé : validez le niveau précédent avec l’examen de validation.`);
    if (toastTimer.current) clearTimeout(toastTimer.current);
    toastTimer.current = setTimeout(() => setToast(null), 3500);
  }, []);

  return (
    <View style={styles.root} testID="dashboard-screen">
      <View style={[styles.header, { paddingTop: insets.top + spacing.md }]}>
        <Container style={styles.headerRow}>
          <Avatar name={user?.avatar ?? "shield-account"} size={44} />
          <Text style={styles.hello} numberOfLines={1} testID="dashboard-greeting">Salut {user?.pseudo} !</Text>
          <View style={styles.pill}><Icon name="target" size={18} color={colors.brandPrimary} /><Text style={styles.pillText}>{s?.accuracy ?? 0}%</Text></View>
          <View style={[styles.pill, { backgroundColor: colors.warningSoft }]} testID="dashboard-streak">
            <Icon name="fire" size={18} color={colors.warning} />
            <Text style={[styles.pillText, { color: colors.warning }]}>{s?.streak_days ?? 0}</Text>
          </View>
        </Container>
        <Container style={styles.cats}>
          {CATEGORIES.map((c) => (
            <Pressable
              key={c.code}
              testID={`category-${c.code}`}
              disabled={!c.active}
              onPress={() => router.push("/(tabs)/library")}
              style={[styles.cat, c.active ? styles.catOn : styles.catOff]}
            >
              <Icon name={specialtyIcon(c.code)} size={18} color={c.active ? colors.onBrandPrimary : colors.muted} />
              <View style={{ alignItems: "center" }}>
                <Text style={[styles.catText, !c.active && { color: colors.muted }]} numberOfLines={1}>{c.label}</Text>
                {!c.active ? <Text style={styles.soon}>bientôt</Text> : null}
              </View>
            </Pressable>
          ))}
        </Container>
      </View>

      <ScrollView
        ref={scroll}
        contentContainerStyle={{ padding: spacing.lg, paddingBottom: bottomChrome + spacing.xl }}
        refreshControl={<RefreshControl refreshing={path.isRefetching} onRefresh={() => { stats.refetch(); path.refetch(); }} />}
      >
        <Container style={{ gap: spacing.lg }}>
          <Text style={styles.kicker}>SUAP · Secours d’urgence et d’assistance aux personnes</Text>
          <StateView loading={path.isLoading} error={path.error} onRetry={path.refetch} />
          <View onLayout={(e) => { pathTop.current = e.nativeEvent.layout.y; setWidth(Math.min(e.nativeEvent.layout.width, CONTENT_MAX_WIDTH)); }}>
            {path.data && width ? (
              <LearningPath levels={path.data.levels} width={width} passPercent={path.data.pass_percent} onChapter={onChapter} onExam={onExam} onLocked={onLocked} onCurrentY={onCurrentY} />
            ) : null}
          </View>

          {s ? (
            <>
              <Text style={styles.section}>S’entraîner</Text>
              <View style={styles.modes}>
                <ModeCard icon="timer-outline" title="Examen blanc" text="30 questions · 30 min" onPress={() => router.push("/exam")} testID="mode-exam" />
                <ModeCard icon="restore" title="Mes erreurs" text={s.to_review ? `${s.to_review} à revoir` : "Rien à revoir"} badge={s.to_review} onPress={() => router.push("/quiz/review")} disabled={!s.to_review} testID="mode-review" />
                <ModeCard icon="sword-cross" title="Défi Binôme" text="Rejoindre / voir" onPress={() => router.push("/challenge")} testID="mode-challenge" />
              </View>
            </>
          ) : null}

          <Text style={styles.section}>Tous les cours</Text>
          <Text style={styles.sub}>Accès libre à tous les cours, sans passer par les questions.</Text>
          {(themes.data ?? []).map((t, i) => (
            <Animated.View key={t.id} entering={FadeInDown.delay(i * 60)}>
              <Pressable testID={`all-courses-${t.id}`} onPress={() => router.push(`/theme/${t.id}`)} style={({ pressed }) => [styles.row, pressed && { opacity: 0.8 }]}>
                <View style={styles.rowIcon}><Icon name="book-open-page-variant" size={24} color={colors.brandPrimary} /></View>
                <View style={{ flex: 1 }}>
                  <Text style={styles.rowTitle} numberOfLines={2}>{t.title}</Text>
                  <Text style={styles.rowMeta}>{t.children_count ?? 0} chapitres</Text>
                </View>
                <Icon name="chevron-right" size={24} color={colors.muted} />
              </Pressable>
            </Animated.View>
          ))}
        </Container>
      </ScrollView>
      {toast ? (
        <Animated.View entering={FadeInDown} style={[styles.toastWrap, { bottom: bottomChrome + 80 }]} pointerEvents="none">
          <Text style={styles.toast} testID="path-locked-toast">{toast}</Text>
        </Animated.View>
      ) : null}
      <AdBanner testID="dashboard-ad-banner" />
    </View>
  );
}

function ModeCard({ icon, title, text, onPress, testID, badge, disabled }: { icon: any; title: string; text: string; onPress: () => void; testID: string; badge?: number; disabled?: boolean }) {
  const styles = useStyles();
  const { colors } = useTheme();
  return (
    <Pressable testID={testID} onPress={onPress} disabled={disabled} style={({ pressed }) => [styles.mode, disabled && { opacity: 0.55 }, pressed && { transform: [{ translateY: 3 }], borderBottomWidth: 2 }]}>
      <View style={styles.modeIcon}>
        <Icon name={icon} size={24} color={colors.onBrandSecondary} />
        {badge ? <View style={styles.modeBadge}><Text style={styles.modeBadgeText}>{badge}</Text></View> : null}
      </View>
      <Text style={styles.modeTitle} numberOfLines={2}>{title}</Text>
      <Text style={styles.modeText} numberOfLines={2}>{text}</Text>
    </Pressable>
  );
}

const useStyles = makeStyles((colors) => ({
  root: { flex: 1, backgroundColor: colors.surface },
  header: { paddingHorizontal: spacing.lg, paddingBottom: spacing.md, borderBottomWidth: 1, borderBottomColor: colors.border, gap: spacing.md },
  headerRow: { flexDirection: "row", alignItems: "center", gap: spacing.sm },
  hello: { flex: 1, fontFamily: fonts.display, fontWeight: "600", fontSize: 20, color: colors.onSurface },
  pill: { flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: spacing.md, height: 36, borderRadius: radius.pill, backgroundColor: colors.brandTertiary },
  pillText: { fontFamily: fonts.display, fontWeight: "700", fontSize: 16, color: colors.brandPrimary },
  cats: { flexDirection: "row", gap: spacing.sm },
  cat: { flex: 1, minHeight: 44, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 4, paddingHorizontal: spacing.sm, borderRadius: radius.md, borderBottomWidth: 3 },
  catOn: { backgroundColor: colors.brandPrimary, borderBottomColor: colors.brandPrimaryDeep },
  catOff: { backgroundColor: colors.surfaceSecondary, borderBottomColor: colors.border },
  catText: { fontFamily: fonts.display, fontWeight: "700", fontSize: 13, color: colors.onBrandPrimary },
  soon: { fontFamily: fonts.text, fontWeight: "800", fontSize: 11, color: colors.muted, textTransform: "uppercase" },
  kicker: { fontFamily: fonts.text, fontWeight: "800", fontSize: 12, letterSpacing: 0.5, color: colors.muted, textTransform: "uppercase" },
  toastWrap: { position: "absolute", left: spacing.lg, right: spacing.lg, zIndex: 10 },
  toast: { padding: spacing.md, overflow: "hidden", borderRadius: radius.md, backgroundColor: colors.warningSoft, fontFamily: fonts.text, fontWeight: "700", color: colors.onSurface },
  section: { fontFamily: fonts.display, fontWeight: "600", fontSize: 20, color: colors.onSurface, marginTop: spacing.sm },
  sub: { fontFamily: fonts.text, fontSize: 14, color: colors.muted, marginTop: -spacing.sm },
  modes: { flexDirection: "row", gap: spacing.sm },
  mode: { flex: 1, padding: spacing.md, borderRadius: radius.md, borderWidth: 2, borderBottomWidth: 4, borderColor: colors.border, gap: 4, backgroundColor: colors.surface },
  modeIcon: { width: 44, height: 44, borderRadius: radius.md, backgroundColor: colors.brandSecondary, alignItems: "center", justifyContent: "center", marginBottom: 4 },
  modeBadge: { position: "absolute", top: -6, right: -6, minWidth: 20, height: 20, paddingHorizontal: 4, borderRadius: 10, backgroundColor: colors.brandPrimary, alignItems: "center", justifyContent: "center" },
  modeBadgeText: { fontFamily: fonts.text, fontWeight: "800", fontSize: 11, color: colors.onBrandPrimary },
  modeTitle: { fontFamily: fonts.display, fontWeight: "600", fontSize: 15, color: colors.onSurface },
  modeText: { fontFamily: fonts.text, fontSize: 11, fontWeight: "700", color: colors.muted },
  row: { flexDirection: "row", alignItems: "center", gap: spacing.md, padding: spacing.lg, borderRadius: radius.md, borderWidth: 2, borderBottomWidth: 4, borderColor: colors.border, backgroundColor: colors.surface },
  rowIcon: { width: 48, height: 48, borderRadius: radius.md, backgroundColor: colors.brandTertiary, alignItems: "center", justifyContent: "center" },
  rowTitle: { fontFamily: fonts.display, fontWeight: "600", fontSize: 16, color: colors.onSurface },
  rowMeta: { fontFamily: fonts.text, fontWeight: "700", fontSize: 12, color: colors.muted },
}));
