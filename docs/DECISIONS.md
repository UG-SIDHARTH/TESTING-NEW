# DECISIONS

Log every technology substitution here.

| Date | Original | Replacement | Reason | Effect on functionality |
|---|---|---|---|---|
| 2026-12-01 | Single `expo-gl` Three.js path across web and native | Platform-specific dedicated `/sim3d` surface: `ThreeSurface.web.tsx` (`THREE.WebGLRenderer` + `OrbitControls` + `Raycaster`) and `ThreeSurface.native.tsx` (`react-native-webview` single-screen WebGL canvas), while keeping all app chrome & controls native | Reliable WebGL/OrbitControls/Raycaster support across React Native Web and mobile without turning the app into a WebView | Preserves full interactive 3D orbit/pan/zoom, object picking, and persistent simulation state across enter/exit |
| 2026-12-01 | Manim `MathTex` equations in local worker | Manim `Text` + `Axes` + `ArrowVectorField` + `MoveAlongPath` when `pdflatex` is absent (`latex_available == False`) | Local Windows dev host lacks MiKTeX/TeX Live (`ffmpeg` is present); `services/sim/Dockerfile` adds TeX Live in Phase 8 | Local Manim MP4 rendering succeeds without crashing on missing `pdflatex`; full `MathTex` active once TeX Live/MiKTeX is present |
