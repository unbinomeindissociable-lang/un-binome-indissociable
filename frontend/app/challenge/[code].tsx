import { useQuery } from "@tanstack/react-query";
import { useLocalSearchParams, useRouter } from "expo-router";
import { ScrollView, Text, View } from "react-native";
import Animated, { FadeInDown, ZoomIn } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api } from "@/src/api";
import { useAuth } from "@/src/auth";
import { Avatar, Button, Container, Icon, ScreenHeader, StateView } from "@/src/components/ui";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

type Challenge = {
  code: string; title: string; creator_pseudo: string; total: number; is_creator: boolean; already_played: boolean;
  leaderboard: { pseudo: string; avatar?: string; score: number; total: number; me: boolean }[];
};

export default function ChallengeScreen() {
  const { code } = useLocalSearchParams<{ code: string }>();
  const { user, loading } = useAuth();
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const styles = useStyles();
  const q = useQuery({ queryKey: ["challenge", code], enabled: !!user, queryFn: () => api<Challenge>(`/challenges/${code}`) });
  const c = q.data;
  const back = () => (router.canGoBack() ? router.back() : router.replace("/(tabs)"));
  const medal = [colors.warning, colors.muted, colors.brandSecondary];

  if (!loading && !user)
    return (
      <View style={[styles.root, { paddingTop: insets.top + spacing.xxl, padding: spacing.lg, gap: spacing.lg }]} testID="challenge-login-required">
        <Text style={styles.big}>Défi {code}</Text>
        <Text style={styles.sub}>Connectez-vous ou créez un compte pour relever ce défi.</Text>
        <Button label="Se connecter" onPress={() => router.push(`/login?next=/challenge/${code}`)} testID="challenge-login-button" />
        <Button label="Créer un compte" variant="secondary" onPress={() => router.push(`/register?next=/challenge/${code}`)} testID="challenge-register-button" />
      </View>
    );

  return (
    <View style={styles.root} testID="challenge-screen">
      <ScreenHeader title="Défi Binôme" subtitle={`Code ${code}`} onBack={back} />
      <ScrollView contentContainerStyle={{ padding: spacing.lg, paddingBottom: spacing.xl }}>
        <Container style={{ gap: spacing.lg }}>
          <StateView loading={q.isLoading} error={q.error} onRetry={q.refetch} />
          {c ? (
            <>
              <Animated.View entering={ZoomIn.springify().damping(12)} style={styles.hero}>
                <Icon name="sword-cross" size={40} color={colors.onBrandPrimary} />
                <Text style={styles.heroTitle}>{c.title}</Text>
                <Text style={styles.heroSub}>Lancé par {c.creator_pseudo} · {c.total} questions</Text>
                <View style={styles.codeBox}><Text style={styles.code} testID="challenge-code">{c.code}</Text></View>
              </Animated.View>
              <Text style={styles.section}>Classement</Text>
              {c.leaderboard.map((p, i) => (
                <Animated.View key={i} entering={FadeInDown.delay(150 + i * 80)} style={[styles.row, p.me && styles.rowMe]} testID={`challenge-rank-${i}`}>
                  <Text style={[styles.rank, { color: medal[i] ?? colors.muted }]}>{i + 1}</Text>
                  <Avatar name={p.avatar ?? "shield-account"} size={40} />
                  <Text style={styles.pseudo} numberOfLines={1}>{p.pseudo}{p.me ? " (vous)" : ""}</Text>
                  <Text style={styles.score}>{p.score}/{p.total}</Text>
                </Animated.View>
              ))}
            </>
          ) : null}
        </Container>
      </ScrollView>
      {c ? (
        <View style={[styles.cta, { paddingBottom: insets.bottom + spacing.lg }]}>
          <Container>
            <Button
              label={c.already_played ? "Rejouer le défi" : "Relever le défi"}
              variant="secondary"
              icon="flash"
              onPress={() => router.push(`/quiz/challenge?code=${c.code}`)}
              testID="challenge-play-button"
            />
          </Container>
        </View>
      ) : null}
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  root: { flex: 1, backgroundColor: colors.surface },
  big: { fontFamily: fonts.display, fontWeight: "700", fontSize: 28, color: colors.onSurface },
  sub: { fontFamily: fonts.text, fontSize: 15, color: colors.muted },
  hero: { alignItems: "center", padding: spacing.xl, borderRadius: radius.lg, backgroundColor: colors.brandPrimary, gap: spacing.sm },
  heroTitle: { fontFamily: fonts.display, fontWeight: "600", fontSize: 22, color: colors.onBrandPrimary, textAlign: "center" },
  heroSub: { fontFamily: fonts.text, fontSize: 14, color: colors.onBrandPrimary, opacity: 0.85 },
  codeBox: { marginTop: spacing.sm, paddingHorizontal: spacing.lg, paddingVertical: spacing.sm, borderRadius: radius.md, backgroundColor: colors.surface },
  code: { fontFamily: fonts.display, fontWeight: "700", fontSize: 24, letterSpacing: 4, color: colors.brandPrimary },
  section: { fontFamily: fonts.display, fontWeight: "600", fontSize: 20, color: colors.onSurface },
  row: { flexDirection: "row", alignItems: "center", gap: spacing.md, padding: spacing.md, borderRadius: radius.md, borderWidth: 2, borderColor: colors.border },
  rowMe: { borderColor: colors.brandPrimary, backgroundColor: colors.brandTertiary },
  rank: { width: 24, fontFamily: fonts.display, fontWeight: "700", fontSize: 20, textAlign: "center" },
  pseudo: { flex: 1, fontFamily: fonts.text, fontWeight: "800", fontSize: 15, color: colors.onSurface },
  score: { fontFamily: fonts.display, fontWeight: "700", fontSize: 18, color: colors.brandPrimary },
  cta: { paddingHorizontal: spacing.lg, paddingTop: spacing.md, borderTopWidth: 1, borderTopColor: colors.border, backgroundColor: colors.surface },
}));
