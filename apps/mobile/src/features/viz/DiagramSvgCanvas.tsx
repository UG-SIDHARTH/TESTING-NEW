import { Diagram2DAnnotation, Diagram2DSpec } from "@apollon/schemas";
import { StyleSheet, View } from "react-native";
import { Gesture, GestureDetector } from "react-native-gesture-handler";
import Animated, { useAnimatedStyle, useSharedValue, withSpring } from "react-native-reanimated";
import Svg, { Circle, Line, Polyline, Text as SvgText } from "react-native-svg";

import { MonochromeTheme } from "../../theme/tokens";

interface DiagramSvgCanvasProps {
  diagram: Diagram2DSpec;
  theme: MonochromeTheme;
  interactive?: boolean;
  externalScale?: number;
  selectedAnnotationId?: string | null;
  onSelectAnnotation?: (ann: Diagram2DAnnotation) => void;
}

export function DiagramSvgCanvas({
  diagram,
  theme,
  interactive = true,
  externalScale = 1,
  selectedAnnotationId,
  onSelectAnnotation,
}: DiagramSvgCanvasProps) {
  const scale = useSharedValue(1);
  const savedScale = useSharedValue(1);
  const translateX = useSharedValue(0);
  const translateY = useSharedValue(0);
  const savedX = useSharedValue(0);
  const savedY = useSharedValue(0);

  const pinch = Gesture.Pinch()
    .enabled(interactive)
    .onUpdate((e) => {
      scale.value = Math.min(4, Math.max(0.75, savedScale.value * e.scale));
    })
    .onEnd(() => {
      savedScale.value = scale.value;
    });

  const pan = Gesture.Pan()
    .enabled(interactive)
    .onUpdate((e) => {
      translateX.value = savedX.value + e.translationX;
      translateY.value = savedY.value + e.translationY;
    })
    .onEnd(() => {
      savedX.value = translateX.value;
      savedY.value = translateY.value;
    });

  const doubleTap = Gesture.Tap()
    .enabled(interactive)
    .numberOfTaps(2)
    .onEnd(() => {
      scale.value = withSpring(1);
      savedScale.value = 1;
      translateX.value = withSpring(0);
      translateY.value = withSpring(0);
      savedX.value = 0;
      savedY.value = 0;
    });

  const composed = Gesture.Simultaneous(pinch, pan, doubleTap);

  const animStyle = useAnimatedStyle(() => ({
    transform: [
      { translateX: translateX.value },
      { translateY: translateY.value },
      { scale: scale.value * externalScale },
    ],
  }));

  const [vx, vy, vw, vh] = diagram.view_box;

  return (
    <View style={[styles.wrap, { backgroundColor: theme.background, borderColor: theme.border }]}>
      <GestureDetector gesture={composed}>
        <Animated.View style={[styles.svgHolder, animStyle]}>
          <Svg viewBox={`${vx} ${vy} ${vw} ${vh}`} width="100%" height="100%">
            {diagram.elements.map((el, idx) => {
              const color = el.color ?? theme.textPrimary;
              if (el.kind === "circle" && el.x != null && el.y != null) {
                return (
                  <Circle
                    key={idx}
                    cx={el.x}
                    cy={el.y}
                    r={el.r ?? 6}
                    fill={color}
                  />
                );
              }
              if ((el.kind === "line" || el.kind === "arrow") && el.points && el.points.length >= 2) {
                const [p1, p2] = el.points;
                return (
                  <Line
                    key={idx}
                    x1={p1[0]}
                    y1={p1[1]}
                    x2={p2[0]}
                    y2={p2[1]}
                    stroke={color}
                    strokeWidth={el.stroke_width ?? 2}
                  />
                );
              }
              if (el.kind === "curve" && el.points && el.points.length >= 2) {
                const ptsAttr = el.points.map((pt) => `${pt[0]},${pt[1]}`).join(" ");
                return (
                  <Polyline
                    key={idx}
                    points={ptsAttr}
                    fill="none"
                    stroke={color}
                    strokeWidth={el.stroke_width ?? 2.2}
                  />
                );
              }
              return null;
            })}

            {diagram.annotations.map((ann) => {
              const selected = ann.id === selectedAnnotationId;
              return (
                <Circle
                  key={ann.id}
                  cx={ann.x}
                  cy={ann.y}
                  r={selected ? 7 : 5}
                  fill={selected ? theme.statusSuccess : theme.textPrimary}
                  stroke={theme.background}
                  strokeWidth={1.5}
                  onPress={() => onSelectAnnotation?.(ann)}
                />
              );
            })}
            {diagram.annotations.map((ann) => (
              <SvgText
                key={`${ann.id}-lbl`}
                x={ann.x + 7}
                y={ann.y - 6}
                fill={theme.textPrimary}
                fontSize={10}
                fontWeight="bold"
                onPress={() => onSelectAnnotation?.(ann)}
              >
                {ann.symbol}
              </SvgText>
            ))}
          </Svg>
        </Animated.View>
      </GestureDetector>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: {
    width: "100%",
    height: 240,
    borderWidth: 1,
    borderRadius: 10,
    overflow: "hidden",
  },
  svgHolder: {
    flex: 1,
  },
});
