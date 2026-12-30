import { MaterialDesignIcons } from "@react-native-vector-icons/material-design-icons";
import * as Haptics from "expo-haptics";
import React from "react";
import { ActivityIndicator, Platform, Pressable, StyleProp, Text, View, ViewStyle } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { CONTENT_MAX_WIDTH, fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

export type IconName = React.ComponentProps<typeof MaterialDesignIcons>["name"];

export function Icon({ name, size = 22, color }: { name: IconName; size?: number; color?: string }) {
  const { colors } = useTheme();
  return <MaterialDesignIcons name={name} size={size} color={color ?? colors.onSurface} />;
}

export function haptic(kind: "light" | "medium" | "success" | "error") {
  if (Platform.OS === "web") return;
  if (kind === "light") Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
  else if (kind === "medium") Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
  else Haptics.notificationAsync(kind === "success" ? Haptics.NotificationFeedbackType.Success : Haptics.NotificationFeedbackType.Error);
}

type Variant = "primary" | "secondary" | "outline" | "success" | "danger";

export function Button({
  label,
  onPress,
  variant = "primary",
  icon,
  disabled,
  loading,
  testID,
  style,
  keepCase,
}: {
  label: string;
  onPress?: () => void;
  variant?: Variant;
  icon?: IconName;
  disabled?: boolean;
  loading?: boolean;
  testID?: string;
  style?: ViewStyle;
  /** show the label exactly as written (no uppercase) */
  keepCase?: boolean;
}) {
  const { colors } = useTheme();
  const styles = useStyles();
  const map: Record<Variant, { bg: string; fg: string; edge: string }> = {
    primary: { bg: colors.brandPrimary, fg: colors.onBrandPrimary, edge: colors.brandPrimaryDeep },
    secondary: { bg: colors.brandSecondary, fg: colors.onBrandSecondary, edge: colors.brandSecondaryDeep },
    success: { bg: colors.success, fg: colors.onSuccess, edge: colors.successDeep },
    danger: { bg: colors.error, fg: colors.onError, edge: colors.brandSecondaryDeep },
    outline: { bg: colors.surface, fg: colors.brandPrimary, edge: colors.borderStrong },
  };
  const c = disabled ? { bg: colors.surfaceTertiary, fg: colors.muted, edge: colors.borderStrong } : map[variant];
  return (
    <Pressable
      testID={testID}
      disabled={disabled || loading}
      onPress={() => {
        haptic("light");
        onPress?.();
      }}
      style={({ pressed }) => [
        styles.btn,
        { backgroundColor: c.bg, borderBottomColor: c.edge, borderColor: variant === "outline" ? colors.borderStrong : c.bg },
        pressed && { transform: [{ translateY: 2 }], borderBottomWidth: 2 },
        style,
      ]}
    >
      {loading ? (
        <ActivityIndicator color={c.fg} />
      ) : (
        <>
          {icon ? <Icon name={icon} size={20} color={c.fg} /> : null}
          <Text style={[styles.btnText, { color: c.fg }, keepCase && { textTransform: "none", letterSpacing: 0 }]}>{label}</Text>
        </>
      )}
    </Pressable>
  );
}

export function ProgressBar({ value, color, height = 10, testID }: { value: number; color?: string; height?: number; testID?: string }) {
  const { colors } = useTheme();
  return (
    <View testID={testID} style={{ height, borderRadius: radius.pill, backgroundColor: colors.surfaceTertiary, overflow: "hidden", flex: 1 }}>
      <View style={{ width: `${Math.max(0, Math.min(100, value))}%`, height, borderRadius: radius.pill, backgroundColor: color ?? colors.success }} />
    </View>
  );
}

export function Avatar({ name, size = 56 }: { name: string; size?: number }) {
  const { colors } = useTheme();
  return (
    <View style={{ width: size, height: size, borderRadius: size / 2, backgroundColor: colors.brandTertiary, alignItems: "center", justifyContent: "center", borderWidth: 2, borderColor: colors.brandPrimary }}>
      <Icon name={name as IconName} size={size * 0.55} color={colors.brandPrimary} />
    </View>
  );
}

export function Container({ children, style }: { children: React.ReactNode; style?: StyleProp<ViewStyle> }) {
  return <View style={[{ width: "100%", maxWidth: CONTENT_MAX_WIDTH, alignSelf: "center" }, style]}>{children}</View>;
}

export function ScreenHeader({ title, subtitle, onBack, right, testID }: { title: string; subtitle?: string; onBack?: () => void; right?: React.ReactNode; testID?: string }) {
  const insets = useSafeAreaInsets();
  const styles = useStyles();
  return (
    <View style={[styles.header, { paddingTop: insets.top + spacing.sm }]} testID={testID}>
      <Container style={styles.headerRow}>
        {onBack ? (
          <Pressable testID="header-back-button" onPress={onBack} style={styles.iconBtn} hitSlop={8}>
            <Icon name="arrow-left" size={24} />
          </Pressable>
        ) : null}
        <View style={{ flex: 1 }}>
          {subtitle ? <Text style={styles.headerSub}>{subtitle}</Text> : null}
          <Text style={[styles.headerTitle, title.length > 60 && { fontSize: 17 }]}>{title}</Text>
        </View>
        {right}
      </Container>
    </View>
  );
}

export function StateView({ loading, error, onRetry, empty, emptyText, emptyIcon = "book-open-variant" }: {
  loading?: boolean; error?: unknown; onRetry?: () => void; empty?: boolean; emptyText?: string; emptyIcon?: IconName;
}) {
  const { colors } = useTheme();
  const styles = useStyles();
  if (loading) return <View style={styles.state}><ActivityIndicator size="large" color={colors.brandPrimary} /></View>;
  if (error)
    return (
      <View style={styles.state} testID="error-state">
        <Icon name="alert-circle-outline" size={40} color={colors.error} />
        <Text style={styles.stateText}>{(error as Error).message || "Erreur de chargement"}</Text>
        {onRetry ? <Button label="Réessayer" variant="outline" onPress={onRetry} testID="retry-button" /> : null}
      </View>
    );
  if (empty)
    return (
      <View style={styles.state} testID="empty-state">
        <View style={styles.emptyIcon}><Icon name={emptyIcon} size={36} color={colors.brandPrimary} /></View>
        <Text style={styles.stateText}>{emptyText}</Text>
      </View>
    );
  return null;
}

export function Badge({ label, tone = "brand" }: { label: string; tone?: "brand" | "success" | "warning" | "error" | "muted" }) {
  const { colors } = useTheme();
  const t = {
    brand: [colors.brandTertiary, colors.onBrandTertiary],
    success: [colors.successSoft, colors.successDeep],
    warning: [colors.warningSoft, colors.warning],
    error: [colors.errorSoft, colors.error],
    muted: [colors.surfaceSecondary, colors.muted],
  }[tone];
  return (
    <View style={{ backgroundColor: t[0], paddingHorizontal: spacing.sm, paddingVertical: 2, borderRadius: radius.pill, alignSelf: "flex-start" }}>
      <Text style={{ color: t[1], fontFamily: fonts.text, fontWeight: "800", fontSize: 11, letterSpacing: 0.3 }}>{label}</Text>
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  btn: {
    minHeight: 52,
    borderRadius: radius.md,
    borderWidth: 2,
    borderBottomWidth: 4,
    paddingHorizontal: spacing.xl,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: spacing.sm,
  },
  btnText: { fontFamily: fonts.display, fontWeight: "600", fontSize: 16, letterSpacing: 0.5, textTransform: "uppercase" },
  header: { backgroundColor: colors.surface, borderBottomWidth: 1, borderBottomColor: colors.border, paddingBottom: spacing.md, paddingHorizontal: spacing.lg },
  headerRow: { flexDirection: "row", alignItems: "center", gap: spacing.md },
  headerTitle: { fontFamily: fonts.display, fontWeight: "600", fontSize: 22, color: colors.onSurface },
  headerSub: { fontFamily: fonts.text, fontWeight: "700", fontSize: 12, color: colors.muted, textTransform: "uppercase", letterSpacing: 0.6 },
  iconBtn: { width: 44, height: 44, borderRadius: 22, alignItems: "center", justifyContent: "center", backgroundColor: colors.surfaceSecondary },
  state: { alignItems: "center", justifyContent: "center", padding: spacing.xxl, gap: spacing.lg },
  stateText: { fontFamily: fonts.text, fontSize: 15, color: colors.muted, textAlign: "center", lineHeight: 22 },
  emptyIcon: { width: 72, height: 72, borderRadius: 36, backgroundColor: colors.brandTertiary, alignItems: "center", justifyContent: "center" },
}));
