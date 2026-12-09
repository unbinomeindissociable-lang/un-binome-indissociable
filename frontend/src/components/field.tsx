import React from "react";
import { Text, TextInput, TextInputProps, View } from "react-native";

import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

export function Field({ label, error, ...props }: TextInputProps & { label: string; error?: string }) {
  const styles = useStyles();
  const { colors } = useTheme();
  const [focus, setFocus] = React.useState(false);
  return (
    <View style={{ gap: spacing.xs }}>
      <Text style={styles.label}>{label}</Text>
      <TextInput
        placeholderTextColor={colors.muted}
        {...props}
        onFocus={(e) => { setFocus(true); props.onFocus?.(e); }}
        onBlur={(e) => { setFocus(false); props.onBlur?.(e); }}
        style={[styles.input, props.multiline && styles.multi, focus && { borderColor: colors.brandPrimary }, props.style]}
      />
      {error ? <Text style={styles.error}>{error}</Text> : null}
    </View>
  );
}

export function FormError({ message, testID = "form-error" }: { message?: string | null; testID?: string }) {
  const styles = useStyles();
  if (!message) return null;
  return <Text testID={testID} style={styles.formError}>{message}</Text>;
}

const useStyles = makeStyles((colors) => ({
  label: { fontFamily: fonts.text, fontWeight: "800", fontSize: 13, color: colors.onSurfaceSecondary },
  input: {
    minHeight: 52, borderRadius: radius.md, borderWidth: 2, borderColor: colors.border, backgroundColor: colors.surfaceSecondary,
    paddingHorizontal: spacing.lg, fontFamily: fonts.text, fontSize: 16, color: colors.onSurface,
  },
  multi: { minHeight: 120, paddingTop: spacing.md, textAlignVertical: "top" },
  error: { fontFamily: fonts.text, fontSize: 12, color: colors.error },
  formError: { fontFamily: fonts.text, fontWeight: "700", fontSize: 14, color: colors.error, backgroundColor: colors.errorSoft, padding: spacing.md, borderRadius: radius.sm, overflow: "hidden" },
}));
