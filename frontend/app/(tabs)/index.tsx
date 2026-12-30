import { useQueries, useQuery } from "@tanstack/react-query";
import { useRouter } from "expo-router";
import { Pressable, RefreshControl, ScrollView, Text, View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { Image } from "expo-image";

import { api, ContentItem } from "@/src/api";
import { AdBanner } from "@/src/ads";
import { useAuth } from "@/src/auth";
import { HeartsPill } from "@/src/components/hearts";
import { PathLevel } from "@/src/components/learning-path";
import { DisclaimerBanner } from "@/src/components/legal";
import { Avatar, Container, Icon } from "@/src/components/ui";
import { IMAGES, specialtyIcon } from "@/src/constants";
import { usesNativeTabs } from "@/src/navigation";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

export type Stats = {
  attempts: number; questions_answered: number; correct_answers: number; accuracy: number;
  courses_completed: number; mistakes: number; to_review: number; streak_days: number;
  per_specialty: { id: string; title: string; code: string; total_courses: number; completed_courses: number; written_courses: number; attempts: number; accuracy: number }[];
};
export type HistoryItem = { id: string; course_id: string | null; mode?: string; course_title: string; score: number; total: number; percent: number; created_at: string };

const CATEGORIES = [
  { code: "SUAP", label: "SUAP", sub: "Secours d’urgence et d’assistance aux personnes · PSC 1, PSE 1, PSE 2, doctrine SSUAP", active: true, image: IMAGES.vsav },
  { code: "INC", label: "INCENDIE", sub: "Lutte contre l’incendie · 5 GTO + doctrine incendies de structures", active: true, image: IMAGES.fpt },
  { code: "JSP", label: "JSP / JMP", sub: "Jeunes sapeurs-pompiers · cycles JSP 1 à 4 et animateurs", active: true, image: undefined },
  { code: "PREPA", label: "PRÉPA CONCOURS PRO", sub: "Concours et examens professionnels · cadre, commandement, doctrine", active: true, image: undefined },
  { code: "SR", label: "SECOURS ROUTIER", sub: "Opérations en milieu routier · doctrine GDO 2025", active: true, image: undefined },
  { code: "FDF", label: "FEUX DE FORÊT", sub: "Feux de forêts et d’espaces naturels · GTO, GNR, FDF 1-5, AER, DIH", active: true, image: undefined },
  { code: "SPE", label: "SPÉCIALITÉS", sub: "15 spécialités : IBNB, canyon, cynotechnie, GRIMP, RCH, RAD, SDE, montagne, aquatique…", active: true, image: undefined },
  { code: "EMP", label: "EMPLOIS ET ENCADREMENT", sub: "De l’équipier à la direction : activités, compétences, évaluation", active: true, image: undefined },
  { code: "DOC", label: "DOCTRINE ET RÉFÉRENCES", sub: "GDO, GTO, GNR, PIO, vadémécums, cadre de la formation", active: true, image: undefined },
];

export default function Home() {
  const { user } = useAuth();
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const styles = useStyles();
  const bottomChrome = usesNativeTabs ? insets.bottom : 0;
  const stats = useQuery({ queryKey: ["me", "stats"], queryFn: () => api<Stats>("/me/stats") });
  const path = useQuery({ queryKey: ["me", "path", "SUAP"], queryFn: () => api<{ levels: PathLevel[]; pass_percent: number }>("/me/path?category=SUAP") });
  const suap = stats.data?.per_specialty.find((p) => p.code === "SUAP");
  const written = (code: string) => {
    const p = stats.data?.per_specialty.find((x) => x.code === code);
    return p ? `${p.written_courses}/${p.total_courses} cours rédigés` : "";
  };
  const themes = useQuery({
    queryKey: ["content", "themes", suap?.id],
    queryFn: () => api<ContentItem[]>(`/content/themes?parent_id=${suap?.id}`),
    enabled: !!suap,
  });
  const s = stats.data;

  const others = useQueries({
    queries: CATEGORIES.filter((c) => c.code !== "SUAP").map((c) => ({
      queryKey: ["me", "path", c.code],
      queryFn: () => api<{ levels: PathLevel[] }>(`/me/path?category=${c.code}`),
    })),
  });
  const levels = path.data?.levels ?? [];
  const levelsOf = (code: string) => (code === "SUAP" ? levels : others[CATEGORIES.findIndex((c) => c.code === code) - 1]?.data?.levels ?? []);
  const progress = (code: string) => {
    const l = levelsOf(code);
    const n = l.filter((x) => x.validated).length;
    return l.length ? `${n}/${l.length} niveau${l.length > 1 ? "x" : ""} validé${n > 1 ? "s" : ""}` : "Bientôt disponible";
  };

  return (
    <View style={styles.root} testID="dashboard-screen">
      <View style={[styles.header, { paddingTop: insets.top + spacing.md }]}>
        <Container style={styles.headerRow}>
          <Avatar name={user?.avatar ?? "shield-account"} size={44} />
          <Text style={styles.hello} numberOfLines={1} testID="dashboard-greeting">Salut {user?.pseudo} !</Text>
          <HeartsPill />
          <View style={[styles.pill, { backgroundColor: colors.warningSoft }]} testID="dashboard-streak">
            <Icon name="fire" size={18} color={colors.warning} />
            <Text style={[styles.pillText, { color: colors.warning }]}>{s?.streak_days ?? 0}</Text>
          </View>
        </Container>
      </View>

      <ScrollView
        contentContainerStyle={{ padding: spacing.lg, paddingBottom: bottomChrome + spacing.xl }}
        refreshControl={<RefreshControl refreshing={path.isRefetching} onRefresh={() => { stats.refetch(); path.refetch(); others.forEach((o) => o.refetch()); }} />}
      >
        <Container style={{ gap: spacing.lg }}>
          <DisclaimerBanner testID="home-disclaimer" />
          <Text style={styles.section}>Choisis ta catégorie</Text>
          <View style={{ gap: spacing.md }}>
            {CATEGORIES.map((c, i) => (
              <Animated.View key={c.code} entering={FadeInDown.delay(i * 70)}>
                <Pressable
                  testID={`category-${c.code}`}
                  disabled={!c.active}
                  onPress={() => router.push({ pathname: "/path/[category]", params: { category: c.code } })}
                  style={({ pressed }) => [styles.catCard, !c.active && styles.catCardOff, pressed && { transform: [{ translateY: 3 }], borderBottomWidth: 2 }]}
                >
                  <View style={{ flex: 1, gap: 4 }}>
                    <Text style={[styles.catTitle, !c.active && { color: colors.muted }]}>{c.label}</Text>
                    <Text style={styles.catSub} numberOfLines={3}>{c.sub}</Text>
                    {c.active ? (
                      <Text style={styles.catProgress} testID={`category-${c.code}-progress`}>
                        {progress(c.code)}
                      </Text>
                    ) : (
                      <View style={styles.soonPill}><Icon name="lock" size={12} color={colors.muted} /><Text style={styles.soon}>Bientôt</Text></View>
                    )}
                    {c.active && written(c.code) ? (
                      <Text style={styles.catWritten} testID={`category-${c.code}-written`}>{written(c.code)}</Text>
                    ) : null}
                  </View>
                  <View style={[styles.catArt, !c.active && { opacity: 0.35 }]}>
                    {c.image ? <Image source={c.image} style={{ width: "100%", height: "100%" }} contentFit="contain" /> : <Icon name={specialtyIcon(c.code)} size={48} color={colors.muted} />}
                  </View>
                </Pressable>
              </Animated.View>
            ))}
          </View>

          {s ? (
            <>
              <Text style={styles.section}>S’entraîner</Text>
              <View style={styles.modes}>
                <ModeCard icon="timer-outline" title="Examen blanc" text="Toutes catégories · 30 min" onPress={() => router.push("/exam")} testID="mode-exam" />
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
  header: { paddingHorizontal: spacing.lg, paddingBottom: spacing.md, borderBottomWidth: 1, borderBottomColor: colors.border, gap: spacing.md, zIndex: 10, elevation: 10 },
  headerRow: { flexDirection: "row", alignItems: "center", gap: spacing.sm },
  hello: { flex: 1, fontFamily: fonts.display, fontWeight: "600", fontSize: 20, color: colors.onSurface },
  pill: { flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: spacing.md, height: 44, borderRadius: radius.pill, backgroundColor: colors.brandTertiary },
  pillText: { fontFamily: fonts.display, fontWeight: "700", fontSize: 16, color: colors.brandPrimary },
  soon: { fontFamily: fonts.text, fontWeight: "800", fontSize: 11, color: colors.muted, textTransform: "uppercase" },
  catCard: { flexDirection: "row", alignItems: "center", gap: spacing.md, padding: spacing.lg, minHeight: 120, borderRadius: radius.lg, borderWidth: 2, borderBottomWidth: 5, borderColor: colors.brandPrimary, backgroundColor: colors.brandTertiary },
  catCardOff: { borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  catTitle: { fontFamily: fonts.display, fontWeight: "700", fontSize: 22, color: colors.brandPrimary },
  catSub: { fontFamily: fonts.text, fontWeight: "600", fontSize: 13, color: colors.onSurfaceSecondary },
  catWritten: { fontFamily: fonts.text, fontSize: 11, color: colors.muted },
  catProgress: { fontFamily: fonts.text, fontWeight: "800", fontSize: 12, color: colors.brandSecondary },
  soonPill: { flexDirection: "row", alignItems: "center", gap: 4, alignSelf: "flex-start", paddingHorizontal: spacing.sm, paddingVertical: 2, borderRadius: radius.pill, backgroundColor: colors.surfaceTertiary },
  catArt: { width: 130, height: 90, alignItems: "center", justifyContent: "center" },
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
