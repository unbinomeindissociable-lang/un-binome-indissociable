import { useQuery } from "@tanstack/react-query";
import { useRouter } from "expo-router";
import { RefreshControl, ScrollView, Text, useWindowDimensions, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, ContentItem } from "@/src/api";
import { AdBanner } from "@/src/ads";
import { SpecialtyCard } from "@/src/components/specialty-card";
import { Container, StateView } from "@/src/components/ui";
import { usesNativeTabs } from "@/src/navigation";
import { fonts, makeStyles, spacing } from "@/src/theme";

export default function Library() {
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const styles = useStyles();
  const { width } = useWindowDimensions();
  const bottomChrome = usesNativeTabs ? insets.bottom : 0;
  const q = useQuery({ queryKey: ["content", "specialties"], queryFn: () => api<ContentItem[]>("/content/specialties") });
  const cols = width >= 900 ? 4 : width >= 600 ? 3 : 2;
  const items = q.data ?? [];
  const rows: ContentItem[][] = [];
  for (let i = 0; i < items.length; i += cols) rows.push(items.slice(i, i + cols));

  return (
    <View style={styles.root} testID="library-screen">
      <View style={[styles.header, { paddingTop: insets.top + spacing.md }]}>
        <Container>
          <Text style={styles.title}>Bibliothèque</Text>
          <Text style={styles.sub}>Choisissez une spécialité pour commencer.</Text>
        </Container>
      </View>
      <ScrollView
        contentContainerStyle={{ padding: spacing.lg, paddingBottom: bottomChrome + spacing.xl }}
        refreshControl={<RefreshControl refreshing={q.isRefetching} onRefresh={q.refetch} />}
      >
        <Container style={{ gap: spacing.md }}>
          <StateView loading={q.isLoading} error={q.error} onRetry={q.refetch} empty={!q.isLoading && !q.error && items.length === 0} emptyText="Aucune spécialité disponible." />
          {rows.map((row, i) => (
            <View key={i} style={{ flexDirection: "row", gap: spacing.md }}>
              {row.map((s) => (
                <SpecialtyCard key={s.id} item={s} onPress={() => router.push(`/specialty/${s.id}`)} />
              ))}
              {Array.from({ length: cols - row.length }).map((_, k) => <View key={`f${k}`} style={{ flex: 1 }} />)}
            </View>
          ))}
        </Container>
      </ScrollView>
      <AdBanner testID="library-ad-banner" />
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  root: { flex: 1, backgroundColor: colors.surface },
  header: { paddingHorizontal: spacing.lg, paddingBottom: spacing.md, borderBottomWidth: 1, borderBottomColor: colors.border },
  title: { fontFamily: fonts.display, fontWeight: "700", fontSize: 28, color: colors.onSurface },
  sub: { fontFamily: fonts.text, fontSize: 14, color: colors.muted, marginTop: 2 },
}));
