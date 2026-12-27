import { Pressable, Text, View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";

import { Schema } from "@/src/api";
import { SourceNote } from "@/src/components/source-note";
import { Icon, IconName } from "@/src/components/ui";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

/** Native step diagram: numbered nodes (with pictograms) linked by a vertical connector, plus equipment, roles and vigilance. */
export function SchemaView({ schema, source, index, onPractice }: { schema: Schema; source?: string | null; index?: number; onPractice?: () => void }) {
  const styles = useStyles();
  const { colors } = useTheme();
  const steps = schema.etapes ?? [];
  return (
    <View style={styles.card} testID={index == null ? "course-schema" : `course-schema-${index}`}>
      <View style={styles.head}>
        <Icon name={schema.type === "arbre" ? "sitemap" : "transit-connection-variant"} size={22} color={colors.onBrandPrimary} />
        <Text style={styles.title}>{schema.titre}</Text>
        {index != null ? <Text style={styles.kicker}>Manœuvre</Text> : null}
      </View>
      <View style={{ padding: spacing.lg }}>
        {schema.materiel?.length ? <Chips icon="toolbox" label="Matériel" items={schema.materiel} /> : null}
        {schema.roles?.length ? <Chips icon="account-group" label="Qui fait quoi" items={schema.roles} list /> : null}
        {steps.map((s, i) => (
          <Animated.View key={i} entering={FadeInDown.delay(i * 70)} style={styles.row}>
            <View style={styles.rail}>
              <View style={[styles.node, i === steps.length - 1 && { backgroundColor: colors.brandSecondary }]}>
                <Text style={styles.nodeText}>{i + 1}</Text>
              </View>
              {i < steps.length - 1 ? <View style={styles.line} /> : null}
            </View>
            <View style={styles.box}>
              <View style={styles.stepHead}>
                {s.icone ? <Icon name={s.icone as IconName} size={20} color={colors.brandSecondary} /> : null}
                <Text style={[styles.stepTitle, { flex: 1 }]}>{s.titre}</Text>
              </View>
              {s.detail ? <Text style={styles.stepDetail}>{s.detail}</Text> : null}
            </View>
          </Animated.View>
        ))}
        {schema.vigilance?.length ? (
          <View style={styles.warn}>
            <View style={styles.stepHead}><Icon name="alert" size={18} color={colors.warning} /><Text style={styles.warnTitle}>Points de vigilance</Text></View>
            {schema.vigilance.map((v, i) => <Text key={i} style={styles.warnText}>• {v}</Text>)}
          </View>
        ) : null}
        {onPractice && schema.type !== "arbre" && steps.length >= 2 ? (
          <Pressable onPress={onPractice} style={({ pressed }) => [styles.practice, pressed && { opacity: 0.8 }]} testID={index == null ? "schema-practice" : `schema-practice-${index}`}>
            <Icon name="play-circle-outline" size={22} color={colors.onBrandSecondary} />
            <Text style={styles.practiceText}>Mode manœuvre guidée</Text>
          </Pressable>
        ) : null}
        {source ? <SourceNote text={source} compact /> : null}
      </View>
    </View>
  );
}

function Chips({ icon, label, items, list }: { icon: IconName; label: string; items: string[]; list?: boolean }) {
  const styles = useStyles();
  const { colors } = useTheme();
  return (
    <View style={{ gap: spacing.xs, marginBottom: spacing.md }}>
      <View style={styles.stepHead}><Icon name={icon} size={18} color={colors.brandPrimary} /><Text style={styles.chipLabel}>{label}</Text></View>
      <View style={list ? { gap: 4 } : styles.chips}>
        {items.map((x, i) => (list ? <Text key={i} style={styles.roleText}>• {x}</Text> : <Text key={i} style={styles.chip}>{x}</Text>))}
      </View>
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  kicker: { fontFamily: fonts.text, fontWeight: "800", fontSize: 11, color: colors.onBrandPrimary, opacity: 0.8, textTransform: "uppercase" },
  practice: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.sm, minHeight: 48, borderRadius: radius.md, backgroundColor: colors.brandSecondary, marginBottom: spacing.md },
  practiceText: { fontFamily: fonts.text, fontWeight: "800", fontSize: 15, color: colors.onBrandSecondary },
  stepHead: { flexDirection: "row", alignItems: "center", gap: spacing.sm },
  chipLabel: { fontFamily: fonts.text, fontWeight: "800", fontSize: 13, color: colors.brandPrimary },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: spacing.xs },
  chip: { fontFamily: fonts.text, fontWeight: "700", fontSize: 13, color: colors.onSurface, backgroundColor: colors.brandTertiary, borderRadius: radius.pill, paddingHorizontal: spacing.md, paddingVertical: 4, overflow: "hidden" },
  roleText: { fontFamily: fonts.text, fontSize: 14, lineHeight: 20, color: colors.onSurfaceSecondary },
  warn: { gap: 4, padding: spacing.md, borderRadius: radius.md, backgroundColor: colors.warningSoft, marginBottom: spacing.md },
  warnTitle: { fontFamily: fonts.text, fontWeight: "800", fontSize: 13, color: colors.onSurface },
  warnText: { fontFamily: fonts.text, fontSize: 14, lineHeight: 20, color: colors.onSurface },
  card: { borderRadius: radius.lg, borderWidth: 2, borderBottomWidth: 4, borderColor: colors.border, overflow: "hidden", backgroundColor: colors.surface },
  head: { flexDirection: "row", alignItems: "center", gap: spacing.sm, backgroundColor: colors.brandPrimary, paddingHorizontal: spacing.lg, paddingVertical: spacing.md },
  title: { flex: 1, fontFamily: fonts.display, fontWeight: "600", fontSize: 17, color: colors.onBrandPrimary },
  row: { flexDirection: "row", gap: spacing.md },
  rail: { width: 36, alignItems: "center" },
  node: { width: 36, height: 36, borderRadius: 18, backgroundColor: colors.brandPrimary, alignItems: "center", justifyContent: "center" },
  nodeText: { fontFamily: fonts.display, fontWeight: "700", fontSize: 16, color: colors.onBrandPrimary },
  line: { width: 3, flex: 1, minHeight: 16, backgroundColor: colors.borderStrong, marginVertical: 2 },
  box: { flex: 1, backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, padding: spacing.md, marginBottom: spacing.md },
  stepTitle: { fontFamily: fonts.text, fontWeight: "800", fontSize: 15, color: colors.onSurface },
  stepDetail: { fontFamily: fonts.text, fontSize: 14, lineHeight: 20, color: colors.onSurfaceSecondary, marginTop: 2 },
}));
