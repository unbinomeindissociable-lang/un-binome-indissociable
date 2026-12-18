import Svg, { Circle, Defs, G, LinearGradient, Path, Polygon, Rect, Stop, Text as SvgText } from "react-native-svg";

// Real-world colours of French fire & rescue equipment (identical in every theme on purpose).
const C = {
  red: "#D62828", redDeep: "#9E1B1B", white: "#FFFFFF", navy: "#1B2A4A", navyDeep: "#111B33",
  silver: "#D9DEE5", yellow: "#F7D23E", blueLight: "#2F80ED", tyre: "#1F2328", rim: "#9AA3AE",
  glass: "#BFE3F5", skin: "#F1C9A5", daeGreen: "#1E9E5A", flame: "#FF8A1F", flameCore: "#FFD23F",
  tree: "#2E7D4F", treeDeep: "#1F5A38", road: "#5A616B", ground: "#A9C98A", sky1: "#CFE6F7", sky2: "#F5FAFE",
  wall: "#C9A27E", smoke: "#9AA0A8",
};

type P = { x?: number; y?: number; s?: number };

/** VSAV (véhicule de secours et d'assistance aux victimes), side view, facing right. 160 x 90 at s=1. */
export function VsavShape({ x = 0, y = 0, s = 1 }: P) {
  return (
    <G transform={`translate(${x} ${y}) scale(${s})`}>
      <Rect x={4} y={14} width={104} height={58} rx={6} fill={C.red} />
      <Path d="M108 30 h26 l18 22 v20 h-44 z" fill={C.red} />
      <Path d="M112 34 h20 l13 16 h-33 z" fill={C.glass} />
      <Rect x={4} y={46} width={148} height={7} fill={C.white} />
      <Rect x={4} y={55} width={148} height={4} fill={C.yellow} />
      <Rect x={14} y={22} width={22} height={16} rx={2} fill={C.glass} />
      <SvgText x={40} y={35} fontSize={8} fontWeight="bold" fill={C.white}>SAPEURS-POMPIERS</SvgText>
      <Rect x={56} y={60} width={10} height={4} fill={C.white} />
      <Rect x={20} y={8} width={30} height={7} rx={3} fill={C.blueLight} />
      <Rect x={114} y={25} width={18} height={6} rx={3} fill={C.blueLight} />
      <Rect x={146} y={60} width={8} height={6} rx={2} fill={C.yellow} />
      <Wheel cx={32} cy={74} />
      <Wheel cx={124} cy={74} />
    </G>
  );
}

/** FPT (fourgon pompe-tonne) with ladder, facing right. 190 x 95 at s=1. */
export function FptShape({ x = 0, y = 0, s = 1 }: P) {
  return (
    <G transform={`translate(${x} ${y}) scale(${s})`}>
      <Rect x={4} y={22} width={134} height={52} rx={5} fill={C.red} />
      <Path d="M138 28 h30 l16 22 v24 h-46 z" fill={C.red} />
      <Path d="M142 32 h23 l12 16 h-35 z" fill={C.glass} />
      {[0, 1, 2, 3].map((i) => <Rect key={i} x={10 + i * 31} y={30} width={26} height={30} rx={2} fill={C.redDeep} />)}
      <Rect x={4} y={62} width={180} height={5} fill={C.silver} />
      <Rect x={6} y={12} width={150} height={4} fill={C.silver} />
      {Array.from({ length: 11 }).map((_, i) => <Rect key={i} x={10 + i * 14} y={8} width={3} height={12} fill={C.silver} />)}
      <Rect x={6} y={18} width={150} height={3} fill={C.silver} />
      <Rect x={146} y={22} width={20} height={6} rx={3} fill={C.blueLight} />
      <Wheel cx={34} cy={76} />
      <Wheel cx={70} cy={76} />
      <Wheel cx={160} cy={76} />
    </G>
  );
}

/** CCF (camion-citerne feux de forêt), 4x4 with cab protection. 150 x 90 at s=1. */
export function CcfShape({ x = 0, y = 0, s = 1 }: P) {
  return (
    <G transform={`translate(${x} ${y}) scale(${s})`}>
      <Rect x={4} y={26} width={92} height={44} rx={8} fill={C.red} />
      <Path d="M96 24 h26 l20 24 v22 h-46 z" fill={C.red} />
      <Path d="M100 28 h19 l14 18 h-33 z" fill={C.glass} />
      <Rect x={4} y={56} width={138} height={5} fill={C.white} />
      <Rect x={100} y={18} width={20} height={6} rx={3} fill={C.blueLight} />
      <Rect x={12} y={18} width={76} height={6} rx={2} fill={C.silver} />
      <Wheel cx={28} cy={74} r={13} />
      <Wheel cx={118} cy={74} r={13} />
    </G>
  );
}

function Wheel({ cx, cy, r = 11 }: { cx: number; cy: number; r?: number }) {
  return (
    <G>
      <Circle cx={cx} cy={cy} r={r} fill={C.tyre} />
      <Circle cx={cx} cy={cy} r={r * 0.45} fill={C.rim} />
    </G>
  );
}

/** Secouriste sapeur-pompier en tenue F1 (bleu marine, bandes réfléchissantes), sac de secours rouge. ~50 x 110. */
export function RescuerShape({ x = 0, y = 0, s = 1, bag = true }: P & { bag?: boolean }) {
  return (
    <G transform={`translate(${x} ${y}) scale(${s})`}>
      <Circle cx={25} cy={12} r={10} fill={C.skin} />
      <Path d="M14 10 a11 11 0 0 1 22 0 z" fill={C.navyDeep} />
      <Path d="M10 26 h30 l4 40 h-38 z" fill={C.navy} />
      <Rect x={8} y={44} width={34} height={4} fill={C.silver} />
      <Rect x={8} y={50} width={34} height={2} fill={C.yellow} />
      <Rect x={20} y={30} width={10} height={5} rx={1} fill={C.red} />
      <Path d="M10 28 l-6 30 h6 l4 -22 z" fill={C.navy} />
      <Path d="M40 28 l6 30 h-6 l-4 -22 z" fill={C.navy} />
      <Rect x={10} y={66} width={13} height={36} fill={C.navyDeep} />
      <Rect x={27} y={66} width={13} height={36} fill={C.navyDeep} />
      <Rect x={10} y={88} width={13} height={3} fill={C.silver} />
      <Rect x={27} y={88} width={13} height={3} fill={C.silver} />
      <Rect x={8} y={100} width={16} height={6} rx={2} fill={C.tyre} />
      <Rect x={26} y={100} width={16} height={6} rx={2} fill={C.tyre} />
      {bag ? (
        <G>
          <Rect x={42} y={56} width={26} height={20} rx={4} fill={C.red} />
          <Rect x={52} y={60} width={6} height={12} fill={C.white} />
          <Rect x={49} y={63} width={12} height={6} fill={C.white} />
          <Path d="M46 56 q9 -8 18 0" stroke={C.redDeep} strokeWidth={2} fill="none" />
        </G>
      ) : null}
    </G>
  );
}

/** Défibrillateur automatisé externe (boîtier vert, cœur et éclair). 40 x 36. */
export function DaeShape({ x = 0, y = 0, s = 1 }: P) {
  return (
    <G transform={`translate(${x} ${y}) scale(${s})`}>
      <Rect x={0} y={0} width={40} height={36} rx={6} fill={C.daeGreen} />
      <Path d="M20 30 C4 20 6 8 14 8 c3 0 5 2 6 4 c1 -2 3 -4 6 -4 c8 0 10 12 -6 22 z" fill={C.white} />
      <Polygon points="21,11 15,21 20,21 18,28 25,17 20,17" fill={C.daeGreen} />
    </G>
  );
}

function Flames({ x, y, s = 1 }: { x: number; y: number; s?: number }) {
  return (
    <G transform={`translate(${x} ${y}) scale(${s})`}>
      <Path d="M20 60 C0 50 4 26 16 10 c0 14 10 14 10 4 c14 16 16 40 -6 46 z" fill={C.flame} />
      <Path d="M20 58 C10 52 12 40 18 30 c2 8 8 8 8 2 c6 10 4 22 -6 26 z" fill={C.flameCore} />
    </G>
  );
}

function Tree({ x, y, s = 1 }: { x: number; y: number; s?: number }) {
  return (
    <G transform={`translate(${x} ${y}) scale(${s})`}>
      <Rect x={13} y={44} width={6} height={14} fill={C.wall} />
      <Polygon points="16,0 32,30 0,30" fill={C.tree} />
      <Polygon points="16,14 34,48 -2,48" fill={C.treeDeep} />
    </G>
  );
}

/** Full-bleed scene used for heroes and specialty cards (covers its box). */
export function SceneArt({ code, testID, align = "xMidYMid" }: { code?: string | null; testID?: string; align?: "xMidYMid" | "xMidYMax" }) {
  const k = (code ?? "HERO").toUpperCase();
  return (
    <Svg width="100%" height="100%" viewBox="0 0 400 300" preserveAspectRatio={`${align} slice`} testID={testID}>
      <Defs>
        <LinearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
          <Stop offset="0" stopColor={k === "INC" || k === "FDF" ? "#F6C9A0" : C.sky1} />
          <Stop offset="1" stopColor={C.sky2} />
        </LinearGradient>
      </Defs>
      <Rect width={400} height={300} fill="url(#sky)" />
      <Rect y={226} width={400} height={74} fill={k === "FDF" ? C.ground : C.road} />
      {k !== "FDF" ? <Rect y={258} width={400} height={4} fill={C.white} opacity={0.6} /> : null}
      {k === "SUAP" ? (
        <G>
          <VsavShape x={150} y={150} s={1.5} />
          <RescuerShape x={70} y={120} s={1} />
          <RescuerShape x={20} y={124} s={0.95} bag={false} />
          <DaeShape x={30} y={196} s={0.9} />
        </G>
      ) : k === "INC" ? (
        <G>
          <Rect x={20} y={90} width={120} height={140} fill={C.wall} />
          {[0, 1].map((r) => [0, 1, 2].map((c) => <Rect key={`${r}${c}`} x={32 + c * 38} y={104 + r * 50} width={24} height={30} fill={C.navyDeep} />))}
          <Circle cx={70} cy={60} r={30} fill={C.smoke} opacity={0.6} />
          <Circle cx={100} cy={40} r={24} fill={C.smoke} opacity={0.5} />
          <Flames x={30} y={70} s={0.9} />
          <Flames x={70} y={100} s={0.7} />
          <FptShape x={150} y={150} s={1.25} />
          <RescuerShape x={150} y={130} s={0.9} bag={false} />
        </G>
      ) : k === "SR" ? (
        <G>
          <Path d="M30 214 l20 -30 h60 l24 30 v16 h-104 z" fill={C.rim} transform="rotate(-8 80 210)" />
          <Rect x={52} y={188} width={40} height={18} fill={C.glass} transform="rotate(-8 80 210)" />
          <Wheel cx={48} cy={232} r={11} />
          <Wheel cx={118} cy={222} r={11} />
          <FptShape x={170} y={150} s={1.15} />
          <RescuerShape x={130} y={126} s={0.9} />
        </G>
      ) : k === "FDF" ? (
        <G>
          {[10, 50, 90, 300, 340].map((tx, i) => <Tree key={tx} x={tx} y={150 + (i % 2) * 14} s={1.2} />)}
          <Flames x={300} y={120} s={1.1} />
          <Flames x={340} y={140} s={0.8} />
          <Circle cx={330} cy={80} r={34} fill={C.smoke} opacity={0.5} />
          <CcfShape x={120} y={156} s={1.3} />
          <RescuerShape x={60} y={130} s={0.9} bag={false} />
        </G>
      ) : (
        <G>
          <FptShape x={10} y={150} s={1.1} />
          <VsavShape x={220} y={158} s={1.1} />
          <RescuerShape x={190} y={126} s={0.95} />
          <DaeShape x={360} y={208} s={0.7} />
        </G>
      )}
    </Svg>
  );
}

/** The path mascot: a VSAV, standalone. */
export function VsavIcon({ width = 72 }: { width?: number }) {
  return (
    <Svg width={width} height={(width * 90) / 160} viewBox="0 0 160 90">
      <VsavShape />
    </Svg>
  );
}
