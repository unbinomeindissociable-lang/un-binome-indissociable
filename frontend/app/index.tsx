import { useQuery } from "@tanstack/react-query";
import { LinearGradient } from "expo-linear-gradient";
import { Redirect, useRouter } from "expo-router";
import { ActivityIndicator, ScrollView, Text, View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, ContentItem } from "@/src/api";
import { useAuth } from "@/src/auth";
import { Image } from "expo-image";
import { Button, Container, Icon, IconName } from "@/src/components/ui";
import { IMAGES, specialtyIcon, STATUTS } from "@/src/constants";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

const FEATURES: { icon: IconName; title: string; text: string }[] = [
  { icon: "book-open-variant", title: "Des cours structurés", text: "Spécialité, thème, chapitre, sous-chapitre : chaque notion trouve sa place." },
  { icon: "checkbox-marked-circle-outline", title: "Des QCM corrigés", text: "Correction immédiate et explication pour chaque réponse." },
  { icon: "chart-line", title: "Votre progression", text: "Score, erreurs, historique : suivez votre évolution séance après séance." },
];

export default function Landing() {
  const { user, loading } = useAuth();
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const styles = useStyles();
  const specs = useQuery({ queryKey: ["content", "specialties"], queryFn: () => api<ContentItem[]>("/content/specialties") });

  if (loading)
    return (
      <View style={[styles.root, { alignItems: "center", justifyContent: "center" }]}>
        <ActivityIndicator color={colors.brandPrimary} />
      </View>
    );
  if (user) return <Redirect href="/(tabs)" />;

  return (
    <View style={styles.root} testID="landing-screen">
      <ScrollView contentContainerStyle={{ paddingBottom: spacing.xl }}>
        <View style={styles.hero}>
          <Image source={{ uri: IMAGES.hero }} style={StyleSheetAbs} contentFit="cover" transition={300} testID="landing-hero-art" />
          <LinearGradient colors={[colors.scrim, "rgba(17,24,39,0.35)", colors.scrim]} style={StyleSheetAbs} />
          <Container style={[styles.heroInner, { paddingTop: insets.top + spacing.xl }]}>
            <View style={styles.logoRow}>
              <View style={styles.logo}><Icon name="account-multiple" size={22} color={colors.onBrandSecondary} /></View>
              <Text style={styles.logoText}>Un Binôme Indissociable</Text>
            </View>
            <Animated.Text entering={FadeInDown.duration(500)} style={styles.heroTitle}>
              Formez-vous.{"\n"}Révisez.{"\n"}Progressez ensemble.
            </Animated.Text>
            <Text style={styles.heroText}>
              L’application gratuite de formation et de révision pour les acteurs de la sécurité civile.
            </Text>
          </Container>
        </View>

        <Container style={styles.section}>
          <Text style={styles.sectionTitle}>Pour qui ?</Text>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chipRow}>
            {STATUTS.filter((s) => s.value !== "autre").map((s) => (
              <View key={s.value} style={styles.chip}><Text style={styles.chipText}>{s.label}</Text></View>
            ))}
          </ScrollView>

          <Text style={styles.sectionTitle}>Ce que vous y trouverez</Text>
          {FEATURES.map((f, i) => (
            <Animated.View key={f.title} entering={FadeInDown.delay(100 * i)} style={styles.feature}>
              <View style={styles.featureIcon}><Icon name={f.icon} size={26} color={colors.brandPrimary} /></View>
              <View style={{ flex: 1 }}>
                <Text style={styles.featureTitle}>{f.title}</Text>
                <Text style={styles.featureText}>{f.text}</Text>
              </View>
            </Animated.View>
          ))}

          <Text style={styles.sectionTitle}>Spécialités disponibles</Text>
          <View style={styles.specGrid}>
            {(specs.data ?? []).map((s) => (
              <View key={s.id} style={styles.specPill} testID={`landing-specialty-${s.code}`}>
                <Icon name={specialtyIcon(s.code)} size={20} color={colors.brandSecondary} />
                <Text style={styles.specText} numberOfLines={1}>{s.title}</Text>
              </View>
            ))}
          </View>
        </Container>
      </ScrollView>
      <View style={[styles.cta, { paddingBottom: insets.bottom + spacing.lg }]}>
        <Container style={{ gap: spacing.md }}>
          <Button label="Commencer gratuitement" variant="secondary" onPress={() => router.push("/register")} testID="landing-register-button" />
          <Button label="J’ai déjà un compte" variant="outline" onPress={() => router.push("/login")} testID="landing-login-button" />
        </Container>
      </View>
    </View>
  );
}

const StyleSheetAbs = { position: "absolute" as const, top: 0, left: 0, right: 0, bottom: 0 };

const useStyles = makeStyles((colors) => ({
  root: { flex: 1, backgroundColor: colors.surface },
  hero: { minHeight: 380, backgroundColor: colors.brandPrimary, justifyContent: "flex-end" },
  heroInner: { padding: spacing.xl, gap: spacing.lg, flex: 1, justifyContent: "space-between" },
  logoRow: { flexDirection: "row", alignItems: "center", gap: spacing.sm },
  logo: { width: 40, height: 40, borderRadius: radius.sm, backgroundColor: colors.brandSecondary, alignItems: "center", justifyContent: "center" },
  logoText: { fontFamily: fonts.display, fontWeight: "600", fontSize: 18, color: colors.onBrandPrimary },
  heroTitle: { fontFamily: fonts.display, fontWeight: "700", fontSize: 38, lineHeight: 44, color: colors.onBrandPrimary, marginTop: spacing.xxl },
  heroText: { fontFamily: fonts.text, fontSize: 16, lineHeight: 24, color: colors.onBrandPrimary, opacity: 0.9 },
  section: { paddingHorizontal: spacing.lg },
  sectionTitle: { fontFamily: fonts.display, fontWeight: "600", fontSize: 20, color: colors.onSurface, marginTop: spacing.xl, marginBottom: spacing.md },
  chipRow: { gap: spacing.sm, paddingRight: spacing.lg },
  chip: { height: 36, flexShrink: 0, paddingHorizontal: spacing.md, borderRadius: radius.pill, backgroundColor: colors.brandTertiary, justifyContent: "center" },
  chipText: { fontFamily: fonts.text, fontWeight: "700", fontSize: 13, color: colors.onBrandTertiary },
  feature: { flexDirection: "row", gap: spacing.lg, alignItems: "center", padding: spacing.lg, borderRadius: radius.md, borderWidth: 2, borderColor: colors.border, borderBottomWidth: 4, marginBottom: spacing.md, backgroundColor: colors.surface },
  featureIcon: { width: 52, height: 52, borderRadius: radius.md, backgroundColor: colors.brandTertiary, alignItems: "center", justifyContent: "center" },
  featureTitle: { fontFamily: fonts.display, fontWeight: "600", fontSize: 17, color: colors.onSurface },
  featureText: { fontFamily: fonts.text, fontSize: 14, lineHeight: 20, color: colors.muted, marginTop: 2 },
  specGrid: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm },
  specPill: { flexDirection: "row", alignItems: "center", gap: spacing.sm, paddingHorizontal: spacing.md, height: 44, borderRadius: radius.md, backgroundColor: colors.surfaceSecondary, flexBasis: "48%", flexGrow: 1 },
  specText: { fontFamily: fonts.display, fontWeight: "600", fontSize: 14, color: colors.onSurface, flexShrink: 1 },
  cta: { paddingHorizontal: spacing.lg, paddingTop: spacing.md, borderTopWidth: 1, borderTopColor: colors.border, backgroundColor: colors.surface },
}));
