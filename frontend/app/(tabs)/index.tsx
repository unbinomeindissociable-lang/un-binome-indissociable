import { useQuery } from "@tanstack/react-query";
import { useRouter } from "expo-router";
import { Pressable, RefreshControl, ScrollView, Text, View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api } from "@/src/api";
import { AdBanner } from "@/src/ads";
import { useAuth } from "@/src/auth";
import { Avatar, Button, Container, Icon, ProgressBar, StateView } from "@/src/components/ui";
import { specialtyIcon, statutLabel } from "@/src/constants";
import { usesNativeTabs } from "@/src/navigation";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

export type Stats = {
  attempts: number; questions_answered: number; correct_answers: number; accuracy: number;
  courses_completed: number; mistakes: number; to_review: number; streak_days: number;
  per_specialty: { id: string; title: string; code: string; total_courses: number; completed_courses: number; attempts: number; accuracy: number }[];
};
export type HistoryItem = { id: string; course_id: string | null; mode?: string; course_title: string; score: number; total: number; percent: number; created_at: string };

export default function Dashboard() {
  const { user } = useAuth();
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const styles = useStyles();
  const bottomChrome = usesNativeTabs ? insets.bottom : 0;
  const stats = useQuery({ queryKey: ["me", "stats"], queryFn: () => api<Stats>("/me/stats") });
  const history = useQuery({ queryKey: ["me", "history"], queryFn: () => api<HistoryItem[]>("/me/history?limit=1") });
  const last = history.data?.[0];
  const s = stats.data;

  return (
    <View style={styles.root} testID="dashboard-screen">
      <View style={[styles.header, { paddingTop: insets.top + spacing.md }]}>
        <Container style={styles.headerRow}>
          <Avatar name={user?.avatar ?? "shield-account"} size={48} />
          <View style={{ flex: 1 }}>
            <Text style={styles.hello} numberOfLines={1} testID="dashboard-greeting">Salut {user?.pseudo} !</Text>
            <Text style={styles.statut}>{statutLabel(user?.statut)}</Text>
          </View>
          <View style={styles.streak} testID="dashboard-streak">
            <Icon name="fire" size={22} color={colors.warning} />
            <Text style={styles.streakText}>{s?.streak_days ?? 0}</Text>
          </View>
        </Container>
      </View>
      <ScrollView
        contentContainerStyle={{ padding: spacing.lg, paddingBottom: bottomChrome + spacing.xl }}
        refreshControl={<RefreshControl refreshing={stats.isRefetching} onRefresh={() => { stats.refetch(); history.refetch(); }} />}
      >
        <Container style={{ gap: spacing.lg }}>
          <StateView loading={stats.isLoading} error={stats.error} onRetry={stats.refetch} />
          {s ? (
            <>
              <Animated.View entering={FadeInDown} style={styles.kpis}>
                <Kpi icon="target" label="Réussite" value={`${s.accuracy}%`} testID="kpi-accuracy" />
                <Kpi icon="book-check" label="Cours faits" value={String(s.courses_completed)} testID="kpi-courses" />
                <Kpi icon="pencil-box-multiple" label="Exercices" value={String(s.attempts)} testID="kpi-attempts" />
              </Animated.View>

              {last ? (
                <Animated.View entering={FadeInDown.delay(80)} style={styles.resume}>
                  <Text style={styles.resumeLabel}>DERNIER EXERCICE</Text>
                  <Text style={styles.resumeTitle} numberOfLines={2}>{last.course_title}</Text>
                  <View style={{ flexDirection: "row", alignItems: "center", gap: spacing.md }}>
                    <ProgressBar value={last.percent} color={colors.brandSecondary} />
                    <Text style={styles.resumePct}>{last.percent}%</Text>
                  </View>
                  <Button label="Reprendre" variant="secondary" icon="play" onPress={() => router.push(last.course_id && last.mode === "course" ? `/course/${last.course_id}` : `/results/${last.id}`)} testID="dashboard-resume-button" />
                </Animated.View>
              ) : (
                <Animated.View entering={FadeInDown.delay(80)} style={styles.resume} testID="dashboard-welcome">
                  <Text style={styles.resumeLabel}>BIENVENUE</Text>
                  <Text style={styles.resumeTitle}>Commencez votre première spécialité</Text>
                  <Text style={styles.resumeText}>Choisissez un cours, lisez-le puis testez-vous avec le QCM.</Text>
                  <Button label="Explorer les spécialités" variant="secondary" onPress={() => router.push("/(tabs)/library")} testID="dashboard-explore-button" />
                </Animated.View>
              )}

              <Text style={styles.section}>S’entraîner</Text>
              <View style={styles.modes}>
                <ModeCard icon="timer-outline" title="Examen blanc" text="30 questions · 30 min" onPress={() => router.push("/exam")} testID="mode-exam" />
                <ModeCard icon="restore" title="Mes erreurs" text={s.to_review ? `${s.to_review} à revoir` : "Rien à revoir"} badge={s.to_review} onPress={() => router.push("/quiz/review")} disabled={!s.to_review} testID="mode-review" />
                <ModeCard icon="sword-cross" title="Défi Binôme" text="Rejoindre / voir" onPress={() => router.push("/challenge")} testID="mode-challenge" />
              </View>

              <Text style={styles.section}>Ma progression</Text>
              {s.per_specialty.map((p, i) => {
                const pct = p.total_courses ? Math.round((100 * p.completed_courses) / p.total_courses) : 0;
                return (
                  <Animated.View key={p.id} entering={FadeInDown.delay(120 + i * 60)}>
                    <Pressable testID={`dashboard-specialty-${p.id}`} onPress={() => router.push(`/specialty/${p.id}`)} style={({ pressed }) => [styles.row, pressed && { opacity: 0.8 }]}>
                      <View style={styles.rowIcon}><Icon name={specialtyIcon(p.code)} size={24} color={colors.brandPrimary} /></View>
                      <View style={{ flex: 1, gap: spacing.xs }}>
                        <Text style={styles.rowTitle}>{p.title}</Text>
                        <View style={{ flexDirection: "row", alignItems: "center", gap: spacing.sm }}>
                          <ProgressBar value={pct} />
                          <Text style={styles.rowMeta}>{p.completed_courses}/{p.total_courses}</Text>
                        </View>
                      </View>
                      <Icon name="chevron-right" size={24} color={colors.muted} />
                    </Pressable>
                  </Animated.View>
                );
              })}
            </>
          ) : null}
        </Container>
      </ScrollView>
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

function Kpi({ icon, label, value, testID }: { icon: any; label: string; value: string; testID: string }) {
  const styles = useStyles();
  const { colors } = useTheme();
  return (
    <View style={styles.kpi} testID={testID}>
      <Icon name={icon} size={22} color={colors.brandSecondary} />
      <Text style={styles.kpiValue}>{value}</Text>
      <Text style={styles.kpiLabel}>{label}</Text>
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  root: { flex: 1, backgroundColor: colors.surface },
  header: { paddingHorizontal: spacing.lg, paddingBottom: spacing.md, borderBottomWidth: 1, borderBottomColor: colors.border },
  headerRow: { flexDirection: "row", alignItems: "center", gap: spacing.md },
  hello: { fontFamily: fonts.display, fontWeight: "600", fontSize: 22, color: colors.onSurface },
  statut: { fontFamily: fonts.text, fontSize: 13, color: colors.muted },
  streak: { flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: spacing.md, height: 40, borderRadius: radius.pill, backgroundColor: colors.warningSoft },
  streakText: { fontFamily: fonts.display, fontWeight: "700", fontSize: 18, color: colors.warning },
  kpis: { flexDirection: "row", gap: spacing.sm },
  kpi: { flex: 1, padding: spacing.md, borderRadius: radius.md, borderWidth: 2, borderBottomWidth: 4, borderColor: colors.border, gap: 2, backgroundColor: colors.surface },
  kpiValue: { fontFamily: fonts.display, fontWeight: "700", fontSize: 24, color: colors.onSurface },
  kpiLabel: { fontFamily: fonts.text, fontWeight: "700", fontSize: 12, color: colors.muted },
  resume: { padding: spacing.xl, borderRadius: radius.lg, backgroundColor: colors.brandPrimary, gap: spacing.md },
  resumeLabel: { fontFamily: fonts.text, fontWeight: "800", fontSize: 12, letterSpacing: 1, color: colors.onBrandPrimary, opacity: 0.7 },
  resumeTitle: { fontFamily: fonts.display, fontWeight: "600", fontSize: 22, color: colors.onBrandPrimary },
  resumeText: { fontFamily: fonts.text, fontSize: 14, lineHeight: 20, color: colors.onBrandPrimary, opacity: 0.85 },
  resumePct: { fontFamily: fonts.display, fontWeight: "700", fontSize: 16, color: colors.onBrandPrimary },
  modes: { flexDirection: "row", gap: spacing.sm },
  mode: { flex: 1, padding: spacing.md, borderRadius: radius.md, borderWidth: 2, borderBottomWidth: 4, borderColor: colors.border, gap: 4, backgroundColor: colors.surface },
  modeIcon: { width: 44, height: 44, borderRadius: radius.md, backgroundColor: colors.brandSecondary, alignItems: "center", justifyContent: "center", marginBottom: 4 },
  modeBadge: { position: "absolute", top: -6, right: -6, minWidth: 20, height: 20, paddingHorizontal: 4, borderRadius: 10, backgroundColor: colors.brandPrimary, alignItems: "center", justifyContent: "center" },
  modeBadgeText: { fontFamily: fonts.text, fontWeight: "800", fontSize: 11, color: colors.onBrandPrimary },
  modeTitle: { fontFamily: fonts.display, fontWeight: "600", fontSize: 15, color: colors.onSurface },
  modeText: { fontFamily: fonts.text, fontSize: 11, fontWeight: "700", color: colors.muted },
  section: { fontFamily: fonts.display, fontWeight: "600", fontSize: 20, color: colors.onSurface, marginTop: spacing.sm },
  row: { flexDirection: "row", alignItems: "center", gap: spacing.md, padding: spacing.lg, borderRadius: radius.md, borderWidth: 2, borderBottomWidth: 4, borderColor: colors.border, backgroundColor: colors.surface },
  rowIcon: { width: 48, height: 48, borderRadius: radius.md, backgroundColor: colors.brandTertiary, alignItems: "center", justifyContent: "center" },
  rowTitle: { fontFamily: fonts.display, fontWeight: "600", fontSize: 16, color: colors.onSurface },
  rowMeta: { fontFamily: fonts.text, fontWeight: "700", fontSize: 12, color: colors.muted },
}));
