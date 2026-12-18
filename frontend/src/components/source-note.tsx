import { Text, View } from "react-native";

import { Icon } from "@/src/components/ui";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

/** "Source : …" citation shown under every course text, schema and attached official page. */
export function SourceNote({ text, code, compact, testID }: { text: string; code?: string | null; compact?: boolean; testID?: string }) {
  const styles = useStyles();
  const { colors } = useTheme();
  return (
    <View style={[styles.box, compact && styles.compact]} testID={testID}>
      <Icon name="bookmark-outline" size={compact ? 16 : 18} color={colors.muted} />
      <Text style={[styles.text, compact && { fontSize: 11 }]}>
        <Text style={styles.label}>Source : </Text>
        {text}
        {code ? ` · fiche ${code}` : ""}
      </Text>
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  box: { flexDirection: "row", gap: spacing.sm, alignItems: "flex-start", padding: spacing.md, borderRadius: radius.sm, backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border },
  compact: { padding: spacing.sm, marginTop: spacing.xs },
  text: { flex: 1, fontFamily: fonts.text, fontSize: 12, lineHeight: 17, color: colors.muted },
  label: { fontWeight: "800", color: colors.onSurfaceSecondary },
}));
