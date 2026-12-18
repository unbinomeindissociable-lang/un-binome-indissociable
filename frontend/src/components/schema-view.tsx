import { Text, View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";

import { ContentItem } from "@/src/api";
import { SourceNote } from "@/src/components/source-note";
import { Icon } from "@/src/components/ui";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

/** Native step diagram: numbered nodes linked by a vertical connector. */
export function SchemaView({ schema, source }: { schema: NonNullable<ContentItem["schema"]>; source?: string | null }) {
  const styles = useStyles();
  const { colors } = useTheme();
  const steps = schema.etapes ?? [];
  return (
    <View style={styles.card} testID="course-schema">
      <View style={styles.head}>
        <Icon name={schema.type === "arbre" ? "sitemap" : "transit-connection-variant"} size={22} color={colors.onBrandPrimary} />
        <Text style={styles.title}>{schema.titre}</Text>
      </View>
      <View style={{ padding: spacing.lg }}>
        {steps.map((s, i) => (
          <Animated.View key={i} entering={FadeInDown.delay(i * 70)} style={styles.row}>
            <View style={styles.rail}>
              <View style={[styles.node, i === steps.length - 1 && { backgroundColor: colors.brandSecondary }]}>
                <Text style={styles.nodeText}>{i + 1}</Text>
              </View>
              {i < steps.length - 1 ? <View style={styles.line} /> : null}
            </View>
            <View style={styles.box}>
              <Text style={styles.stepTitle}>{s.titre}</Text>
              {s.detail ? <Text style={styles.stepDetail}>{s.detail}</Text> : null}
            </View>
          </Animated.View>
        ))}
        {source ? <SourceNote text={source} compact /> : null}
      </View>
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  card: { borderRadius: radius.lg, borderWidth: 2, borderBottomWidth: 4, borderColor: colors.border, overflow: "hidden", backgroundColor: colors.surface },
  head: { flexDirection: "row", alignItems: "center", gap: spacing.sm, backgroundColor: colors.brandPrimary, paddingHorizontal: spacing.lg, paddingVertical: spacing.md },
  title: { flex: 1, fontFamily: fonts.display, fontWeight: "600", fontSize: 17, color: colors.onBrandPrimary },
  row: { flexDirection: "row", gap: spacing.md },
  rail: { width: 36, alignItems: "center" },
  node: { width: 36, height: 36, borderRadius: 18, backgroundColor: colors.brandPrimary, alignItems: "center", justifyContent: "center" },
  nodeText: { fontFamily: fonts.display, fontWeight: "700", fontSize: 16, color: colors.onBrandPrimary },
  line: { width: 3, flex: 1, minHeight: 16, backgroundColor: colors.brandTertiary, marginVertical: 2 },
  box: { flex: 1, backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, padding: spacing.md, marginBottom: spacing.md },
  stepTitle: { fontFamily: fonts.text, fontWeight: "800", fontSize: 15, color: colors.onSurface },
  stepDetail: { fontFamily: fonts.text, fontSize: 14, lineHeight: 20, color: colors.onSurfaceSecondary, marginTop: 2 },
}));
