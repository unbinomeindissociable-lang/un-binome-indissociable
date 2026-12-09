import { useQuery } from "@tanstack/react-query";
import { useLocalSearchParams, useRouter } from "expo-router";
import { Pressable, ScrollView, Text, View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, ContentItem } from "@/src/api";
import { Container, Icon, ProgressBar, ScreenHeader, StateView } from "@/src/components/ui";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

type Tree = (ContentItem & { chapters: (ContentItem & { subchapters: (ContentItem & { courses: ContentItem[] })[] })[] })[];

export default function ThemeScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const styles = useStyles();
  const theme = useQuery({ queryKey: ["content", "themes", "one", id], queryFn: () => api<ContentItem>(`/content/themes/${id}`) });
  const sid = theme.data?.specialty_id;
  const tree = useQuery({ queryKey: ["tree", sid], enabled: !!sid, queryFn: () => api<Tree>(`/specialties/${sid}/tree`) });
  const node = tree.data?.find((t) => t.id === id);
  const chapters = node?.chapters ?? [];

  return (
    <View style={styles.root} testID="theme-screen">
      <ScreenHeader
        title={theme.data?.title ?? "Thème"}
        subtitle={theme.data?.breadcrumb?.[0]?.title}
        onBack={() => (router.canGoBack() ? router.back() : router.replace("/(tabs)/library"))}
      />
      <ScrollView contentContainerStyle={{ padding: spacing.lg, paddingBottom: insets.bottom + spacing.xl }}>
        <Container style={{ gap: spacing.lg }}>
          <StateView loading={theme.isLoading || tree.isLoading} error={theme.error || tree.error} onRetry={() => { theme.refetch(); tree.refetch(); }} />
          {theme.data?.description ? <Text style={styles.desc}>{theme.data.description}</Text> : null}
          <StateView empty={!!tree.data && chapters.length === 0} emptyText="Aucun chapitre publié dans ce thème pour le moment." />
          {chapters.map((ch, ci) => {
            const all = ch.subchapters.flatMap((s) => s.courses);
            const done = all.filter((c) => c.completed).length;
            return (
              <Animated.View key={ch.id} entering={FadeInDown.delay(ci * 70)} style={styles.chapter} testID={`chapter-${ch.id}`}>
                <View style={styles.chHead}>
                  <View style={[styles.ring, done === all.length && all.length > 0 && { backgroundColor: colors.success }]}>
                    <Text style={styles.ringText}>{ci + 1}</Text>
                  </View>
                  <View style={{ flex: 1 }}>
                    <Text style={styles.chTitle}>{ch.title}</Text>
                    <View style={{ flexDirection: "row", alignItems: "center", gap: spacing.sm, marginTop: 4 }}>
                      <ProgressBar value={all.length ? (100 * done) / all.length : 0} height={8} />
                      <Text style={styles.meta}>{done}/{all.length}</Text>
                    </View>
                  </View>
                </View>
                {ch.subchapters.length === 0 ? <Text style={styles.meta}>Aucun sous-chapitre.</Text> : null}
                {ch.subchapters.map((sc) => (
                  <View key={sc.id} style={{ gap: spacing.sm }}>
                    <Text style={styles.scTitle}>{sc.title}</Text>
                    {sc.courses.length === 0 ? <Text style={styles.meta}>Aucun cours publié.</Text> : null}
                    {sc.courses.map((c) => (
                      <Pressable key={c.id} testID={`course-row-${c.id}`} onPress={() => router.push(`/course/${c.id}`)} style={({ pressed }) => [styles.course, c.completed && styles.courseDone, pressed && { opacity: 0.8 }]}>
                        <Icon name={c.completed ? "check-circle" : "book-open-page-variant"} size={22} color={c.completed ? colors.success : colors.brandPrimary} />
                        <Text style={styles.courseTitle} numberOfLines={2}>{c.title}</Text>
                        <Icon name="chevron-right" size={22} color={colors.muted} />
                      </Pressable>
                    ))}
                  </View>
                ))}
              </Animated.View>
            );
          })}
        </Container>
      </ScrollView>
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  root: { flex: 1, backgroundColor: colors.surfaceSecondary },
  desc: { fontFamily: fonts.text, fontSize: 15, lineHeight: 22, color: colors.onSurfaceSecondary },
  chapter: { backgroundColor: colors.surface, borderRadius: radius.lg, padding: spacing.lg, gap: spacing.md, borderWidth: 2, borderBottomWidth: 4, borderColor: colors.border },
  chHead: { flexDirection: "row", gap: spacing.md, alignItems: "center" },
  ring: { width: 48, height: 48, borderRadius: 24, backgroundColor: colors.brandPrimary, alignItems: "center", justifyContent: "center" },
  ringText: { fontFamily: fonts.display, fontWeight: "700", fontSize: 20, color: colors.onBrandPrimary },
  chTitle: { fontFamily: fonts.display, fontWeight: "600", fontSize: 18, color: colors.onSurface },
  meta: { fontFamily: fonts.text, fontWeight: "700", fontSize: 12, color: colors.muted },
  scTitle: { fontFamily: fonts.text, fontWeight: "800", fontSize: 13, color: colors.brandSecondary, textTransform: "uppercase", letterSpacing: 0.6, marginTop: spacing.xs },
  course: { flexDirection: "row", alignItems: "center", gap: spacing.md, minHeight: 52, paddingHorizontal: spacing.md, borderRadius: radius.md, backgroundColor: colors.surfaceSecondary },
  courseDone: { backgroundColor: colors.successSoft },
  courseTitle: { flex: 1, fontFamily: fonts.text, fontWeight: "700", fontSize: 15, color: colors.onSurface },
}));
