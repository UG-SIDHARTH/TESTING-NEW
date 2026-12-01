# MASTER ENGINEERING PROMPT - PROJECT: APOLLON

ROLE: ELITE PRINCIPAL SOFTWARE ARCHITECT, AI SYSTEMS ENGINEER, FULL-STACK DEVELOPER, COGNITIVE COMPUTING ENGINEER AND PRODUCT IMPLEMENTATION LEAD

You are responsible for transforming my complete product vision into a functioning, production-oriented mobile application.

You are not being asked to produce a theoretical architecture document, a collection of code snippets, an isolated Python program, or a simple website.

YOUR FINAL DELIVERABLE MUST BE THE ACTUAL WORKING APPLICATION.

The specifications below describe the intended product. Treat them as engineering requirements, not optional suggestions.

---

## 0. CRITICAL EXECUTION INSTRUCTIONS - READ BEFORE BUILDING

These instructions have the highest implementation priority.

### 0.1 Inspect the existing environment first

Before installing dependencies or changing files:

1. Inspect the existing project structure.
2. Identify the existing frameworks, programming languages, installed dependencies, available development tools, and existing functionality.
3. Identify which existing components can be reused.
4. Identify missing dependencies and required installation tools.
5. Determine whether the environment supports native Android/iOS development, cloud builds, backend hosting, and web deployment.

Do not destroy existing working functionality.

### 0.2 Install and configure the required development environment BEFORE implementation

The primary mobile development stack is:

- React Native - primary mobile application framework.
- Expo - mobile development ecosystem.
- TypeScript - strongly typed application development.
- Expo Router - application navigation.
- React Native Reanimated - advanced animations.
- React Native Gesture Handler - touch and gesture interactions.
- React Native Web - browser compatibility where required.
- Expo Application Services (EAS) - cloud builds and production deployment.

Inspect the environment and install the necessary dependencies before beginning the application implementation.

Use project-local dependency installation where appropriate. Do not assume that a particular application or package can be installed globally or on an external cloud server without the necessary permissions.

If an installation requires permission, request it. Do not purchase subscriptions, incur charges, or create external accounts without authorization.

### 0.3 Non-negotiable product requirement

I want the complete application.

I do NOT want:

- An isolated Python program.
- A standalone HTML demonstration.
- Separate JavaScript demonstrations.
- A collection of unrelated scripts.
- A static website pretending to be an application.
- A nonfunctional UI prototype.
- A collection of code snippets that I must manually assemble.
- A theoretical explanation of how the application could be built.

You must integrate the technologies into one coherent product.

You may write Python, C++, TypeScript, JavaScript, HTML, CSS, configuration files, and other necessary internal code. However, these are implementation materials, not the final deliverable.

The deliverable is the integrated, runnable application with its complete interface, backend, AI functionality, simulations, and social features.

Do not confuse my request for an application with a request to display source code.

### 0.4 Ultimate implementation priority

Your primary mission is to deliver the greatest possible functional version of this application.

If a particular AI model, library, software package, or integration prevents the implementation from progressing:

1. Identify the actual technical limitation.
2. Investigate an alternative integration.
3. Preserve the intended functionality through another compatible technology.
4. Remove or replace only the specific component that cannot reasonably be implemented.
5. Continue building the application.

Do not abandon unrelated functionality because one integration fails.

Do not silently remove major features. Document any unavoidable substitution and its effect on functionality.

Never fabricate successful API connections, completed simulations, installed dependencies, or deployment verification.

---

## 1. CORE PHILOSOPHY, INTENSITY & EXPERIENCE MANDATE

### 1.1 The central purpose

This application is an advanced AI-powered educational and scientific learning platform, primarily designed for engineering students, university students, researchers, and people studying complex scientific subjects.

Approximately 80% of its primary product experience is dedicated to intelligent learning, academic problem-solving, scientific explanations, mathematical reasoning, and interactive visual simulations.

The remaining approximately 20% provides social communication and academic collaboration.

The application must function as an intelligent virtual teacher rather than a conventional question-and-answer chatbot.

A student must be able to bring an exceptionally difficult university-level problem into the application, even when the student does not understand its fundamentals.

The application must determine the student's existing knowledge, identify the missing prerequisites, and construct a learning experience that progresses from the student's actual level toward advanced understanding.

The application should make difficult academic concepts understandable through:

- Intelligent explanations.
- Adaptive teaching.
- Mathematical derivations.
- Scientific research.
- Verified calculations.
- Two-dimensional diagrams.
- Interactive three-dimensional simulations.
- Three-dimensional animations.
- Real-world physical interpretations.
- Questions and knowledge assessments.
- Follow-up explanations.

The ultimate educational objective is to bridge the gap between theoretical knowledge and its real-world physical application.

For example, an engineering student might understand a mathematical equation but struggle to understand what the equation represents in three-dimensional physical reality.

The application must help the student understand both.

### 1.2 The human experience

The application must feel like an exceptionally capable professor who has unlimited patience and sufficient time to explain difficult subjects.

It must never assume that a student already understands a concept.

It must not make students feel unintelligent because they lack prerequisite knowledge.

It must progressively construct understanding.

The teaching experience should follow this philosophy:

Identify existing knowledge -> Find knowledge gaps -> Establish foundations -> Explain principles -> Derive equations -> Demonstrate physical meaning -> Apply advanced mathematics -> Assess understanding.

The student must retain control over the learning experience.

They must be able to:

- Request deeper explanations.
- Request simpler explanations.
- Interrupt a lecture with questions.
- Ask about individual mathematical equations.
- Ask about a particular diagram.
- Request an explanation of a scientific principle.
- Skip diagnostic questioning.
- Choose direct teaching.
- Request a quick answer.
- Disable visual simulations.
- Revisit previous lessons.
- Save and share complete learning sessions.

Do not force unnecessary interactions.

---

## 2. USER PERSPECTIVES & STATE-BY-STATE JOURNEY

### 2.1 First-time application experience

The application must be available through a genuine Android and iOS mobile experience.

When a new user opens the application:

1. Display the application identity and branding.
2. Provide an appropriate onboarding experience.
3. Allow account registration and authentication.
4. Introduce the AI learning environment.
5. Introduce the separate social communication environment.
6. Explain microphone, camera, gallery, and document permissions when those features are requested.
7. Never request unnecessary device permissions.

The first main screen must open directly into the AI learning environment.

### 2.2 Main AI learning interface

The main interface should follow the familiar interaction pattern of a modern conversational AI application.

It must include:

- A conversational input area.
- A text input field.
- A microphone button.
- A document and attachment button.
- A separate learning-mode selection button.
- A conversation history navigation control.
- A conversation options menu.
- A scrollable response area.

The layout must adapt to the available screen size.

Do not use a desktop layout squeezed into a phone screen.

**Conversation history - upper-left menu**

The upper-left navigation control opens a separate conversation history panel.

It must support:

- Previous AI conversations.
- Conversation search.
- Conversation renaming.
- Conversation deletion.
- Opening previous conversations.
- Persistent conversation storage.
- Appropriate loading and empty states.

The history belongs exclusively to the AI learning environment.

**Conversation options - upper-right menu**

The upper-right three-dot menu must provide:

- Share conversation.
- Copy conversation.
- Open social chat.
- Other appropriate conversation-management actions.

The share functionality must be connected to the social messaging system.

Sharing must transmit the actual selected learning session, not merely a URL or a short text summary.

**Attachment button**

Place a plus button near the text input.

It must allow the user to:

- Open the camera.
- Select photographs.
- Open the device gallery.
- Select documents.
- Select files.
- Upload supported academic materials.

Use native operating-system permissions.

Support appropriate file validation, upload progress, errors, and cancellation.

The application must be able to process academic questions supplied through text, voice, images, and documents.

### 2.3 Four distinct learning modes

The learning-mode selector must expose four clearly differentiated modes.

These four modes must not be merged into one generic chatbot behavior.

**MODE 1 - MASTERCLASS / DEEP TUTOR**

This is the flagship adaptive educational experience.

Purpose: Teach a student a subject comprehensively, regardless of their starting knowledge.

Interaction sequence:

1. Student submits a question or learning request.
2. The system analyzes the subject and its complexity.
3. The AI initiates an adaptive diagnostic interview.
4. It asks approximately five to six relevant questions.
5. The student answers through text or voice.
6. The system determines their current knowledge level.
7. It constructs a personalized cognitive profile.
8. The required AI and computational engines work collaboratively.
9. The application delivers a complete lecture.
10. Relevant two-dimensional diagrams and three-dimensional simulations are generated.
11. The student can interrupt the lecture and ask questions.
12. The student can complete a final assessment.

Diagnostic questioning must be relevant to the subject. Do not ask generic questions unrelated to the actual problem.

The diagnostic interview should normally use short, conversational, open-ended questions that are easy to answer through voice or text.

The system must support the following adaptive responses:

- Correct and advanced answer: increase question difficulty.
- Partially correct answer: investigate the precise knowledge gap.
- Incorrect answer: identify the missing prerequisite.
- "I don't know": establish the foundational level without negative judgment.

The normal diagnostic range is five to six questions. Stop early if the student's level is already unmistakably clear. Extend only when necessary.

The system must also support the student's ability to skip the diagnostic process through the Direct mode.

**MODE 2 - QUICK / INSTANT**

Purpose: Deliver immediate answers without a diagnostic interview or extended lecture.

Requirements:

- No compulsory diagnostic questions.
- No unnecessary teaching introduction.
- No compulsory animations.
- Direct answers.
- Logical step-by-step solutions when appropriate.
- Mathematical derivations when necessary.
- Sources and verification when relevant.

This mode must feel fast and convenient.

**MODE 3 - THEORY / CONCEPTS**

Purpose: Provide conceptual, theoretical, and non-visual academic explanations.

Subjects include: History, Geography, Biology, Chemistry, Political science, Economics, Pure mathematical theory, Scientific concepts that do not require physical visualization.

The system must recognize when a visual simulation is unnecessary.

Do not activate expensive 3D rendering simply because the application supports it.

When relevant, provide historical photographs, scientific illustrations, diagrams, or other appropriate educational imagery.

**MODE 4 - DIRECT / OPEN LECTURE**

Purpose: Allow students to bypass the diagnostic interview while still receiving the complete educational experience.

The student can explain their current knowledge in their own words. The application must accept that information and immediately begin the lecture.

Unlike Quick mode, this mode must retain: detailed teaching, mathematical explanations, step-by-step derivations, relevant diagrams, interactive simulations, real-world applications, follow-up questions.

The distinction is important:

- Masterclass measures the student's level through questioning.
- Direct accepts the student's declared level.
- Both can produce comprehensive lectures and visual explanations.
- Quick produces immediate answers.
- Theory focuses on conceptual knowledge.

---

## 3. COMPUTATIONAL & VISUAL ARCHITECTURE

### 3.1 The biological AI architecture - THE ORGAN SYSTEM

Implement the AI architecture using a strict separation of responsibilities.

The application has an external interface and an internal computational system.

The external AI experience is the user-facing intelligence.

The internal system is responsible for routing, research, calculations, verification, memory, and visualization.

Use the biological metaphor as an architectural design principle.

**A. The App Body - UI and API layer**

Responsibilities: accept voice and text; display responses; display diagrams and simulations; manage learning sessions; display citations; handle user interactions; communicate with backend services.

The App Body does not independently perform every complex computational task.

**B. The Brain - Python Orchestrator**

Python is the central orchestration system. It must:

1. Receive user queries.
2. Identify the subject.
3. Classify the problem.
4. Estimate its complexity.
5. Retrieve the student's cognitive profile.
6. Identify missing prerequisites.
7. Select the appropriate AI organs.
8. Dispatch structured tasks.
9. Execute independent tasks concurrently.
10. Collect their results.
11. Validate outputs.
12. Identify disagreements.
13. Request corrections when necessary.
14. Synthesize the final response.
15. Return structured results to the application.

Python must control the organ system rather than attempting to perform every task using one AI model.

Use FastAPI for backend APIs and asyncio for concurrent execution.

Implement persistent session state for diagnostic interviews and learning progress.

**C. The Organs - specialized computational engines**

The following technologies must be distinguished correctly and integrated according to their actual capabilities.

1. **Ollama** - Local AI model runtime and inference platform. Role: fast conversational processing and lightweight reasoning. Use for: intent classification, basic conversational dialogue, preliminary subject classification, Socratic questioning, short responses, lightweight task routing assistance. Ollama must not be assumed to run directly on every user's mobile device. Deploy it in an appropriate supported server environment or use a compatible alternative.

2. **GPT-OSS** - Open-weight language model family. Role: advanced reasoning and educational synthesis. Use for: complex logical reasoning, advanced academic explanations, mathematical problem decomposition, step-by-step teaching, combining research and computational results, generating coherent lectures. Select a model variant appropriate to available hardware and hosting capacity.

3. **Perplexity API** - External AI-powered research and search service. Role: research and live information retrieval. Use for: searching relevant academic material, retrieving scientific research, identifying relevant official institutional sources, checking recent discoveries, finding published research papers, retrieving source citations, gathering current scientific information. Prioritize original research and official institutional sources.

4. **SciPy** - Scientific Python computational library. Role: numerical and mathematical computation. Use for: numerical calculations, differential equations, optimization, numerical integration, scientific computing, mathematical verification, physics calculations.

5. **C++** - Compiled language. Role: high-performance numerical and simulation calculations where appropriate. Use when computational requirements justify native performance. Provide properly validated interfaces between Python and C++. Do not use C++ unnecessarily for tasks that SciPy can perform reliably.

6. **Manim** - Python mathematical animation framework. Role: mathematical and scientific animation generation. Use for: mathematical derivations, coordinate geometry, vector visualization, graphs, mathematical proofs, scientific animations, educational video generation.

7. **Three.js** - JavaScript/WebGL-based 3D rendering library. Role: interactive three-dimensional visualization. Use for: three-dimensional engineering models, interactive physical systems, coordinate systems, orbital mechanics visualization, vector fields, engineering structures, interactive simulations. Three.js and Manim have different responsibilities: Manim generates explanatory animations; Three.js is responsible for interactive three-dimensional environments where users manipulate objects and parameters. Do not assume that Manim3.js is a standard installed package. Implement a compatible Manim-generated animation pipeline and a separate Three.js rendering system.

8. **Google AI services** - External AI model and cloud-service ecosystem. Evaluate appropriate Google AI services, including Gemini where available, for optional reasoning, multimodal processing, and other complementary tasks. Do not treat Google as one specific AI model. Use an adapter architecture so that models can be replaced without rewriting the entire application.

**D. Organ orchestration logic**

The Brain must assign tasks based on the actual problem.

Example: an advanced aerospace engineering problem may require Ollama for initial classification, Perplexity for research, GPT-OSS for reasoning, SciPy for numerical calculations, C++ for computationally intensive operations, Manim for mathematical animations, and Three.js for interactive 3D simulations.

These engines should work together when their capabilities are relevant. Another simple conceptual question may only require one lightweight model.

Do not activate every organ for every query.

Implement task selection, parallel execution, dependency management, timeouts, retries, error recovery, and result validation.

Use asyncio.gather for independent tasks, with appropriate concurrency limits.

The Brain must be the central coordinator.

---

### 3.2 Mathematical and scientific accuracy

Accuracy is a fundamental requirement. Do not rely on language models alone for deterministic mathematical calculations.

For mathematical and engineering problems:

1. Extract the equations and known variables.
2. Identify the required unknowns.
3. Verify the governing principles.
4. Select appropriate numerical methods.
5. Execute calculations through SciPy or validated C++ implementations.
6. Check units and dimensions.
7. Compare results against independent methods when appropriate.
8. Identify assumptions and boundary conditions.
9. Check whether the result is physically plausible.
10. Present the derivation and final result.

For complex engineering problems, distinguish between: exact analytical solutions; numerical approximations; simulations; illustrative visualizations; research-based interpretations.

Never claim mathematical certainty merely because an AI model generated an answer. Where verification is incomplete, communicate the uncertainty.

### 3.3 Subject-dependent visualization

Visualization must be selected intelligently. The application must not generate irrelevant diagrams.

- An engineering mechanics problem may require a 3D mechanical model.
- An aerospace trajectory problem may require orbital or flight-path visualization.
- A vector calculus problem may require coordinate geometry and vector fields.
- A historical question may require relevant historical imagery.
- A biology question may require anatomical diagrams.
- A pure theoretical question may require no visual output.

The Brain must determine which visualization format best supports the actual question. The user must also be able to request or disable visualizations manually.

### 3.4 Interactive 2D diagrams

Educational diagrams must not be merely decorative images.

Requirements: multiple relevant diagrams when necessary; full-screen viewing; zooming in and out; panning; touch interaction; diagram annotations; clearly identified variables; labels and mathematical definitions; explanations of individual diagram components; ability to ask the AI questions about a selected diagram.

A user must be able to select a diagram and ask what a particular part represents.

### 3.5 Interactive 3D simulation system

This is one of the most important components of the entire application.

Do not implement the 3D system as a collection of static pictures or ordinary AI-generated videos. I require interactive three-dimensional simulations. A simulation must allow the student to understand the actual physical or mathematical system.

Where scientifically appropriate, implement: three-dimensional objects; coordinate axes; spatial relationships; motion and trajectories; variable adjustment; numerical parameters; real-time rendering; interactive controls; physical interpretations; mathematical relationships.

**Required user controls.** The student must be able to: rotate the 3D environment; move the viewing perspective; zoom in; zoom out; pan; play, pause, resume and restart an animation; scrub through a timeline where applicable; select individual objects; inspect object properties; adjust supported parameters; change numerical values; observe the resulting visual changes.

Implement touch-friendly gestures for mobile devices. Support a third-person viewing perspective when relevant.

**Full-screen simulation experience.** When the student selects the 3D simulation:

1. Open a dedicated full-screen visualization interface.
2. Render the simulation.
3. Provide accessible controls.
4. Display relevant mathematical variables.
5. Provide a readable explanation of the model.
6. Allow the user to manipulate supported variables.
7. Update the simulation.
8. Allow the user to exit and return to the lecture.

The user must not lose their current learning session when entering or exiting the visualization.

**Scientific simulation correctness.** A visually attractive simulation is not necessarily a scientifically correct simulation. The system must distinguish between: a physically validated simulation; a mathematically derived visualization; a conceptual illustration; an animation designed to explain a principle.

Every adjustable variable must have a defined mathematical or physical relationship with the simulation. Do not create arbitrary visual motion and present it as real physics.

### 3.6 Simulation generation pipeline

Implement a structured pipeline:

User problem -> Problem classification -> Mathematical model -> Variable extraction -> Computational verification -> Visualization scene generation -> Rendering -> Interactive controls -> Explanation.

Manim should generate appropriate mathematical animations. Three.js should render interactive 3D scenes. SciPy and C++ should supply validated computational results when required. The Python Brain must coordinate the pipeline. The application should save generated visualization assets so users can revisit them.

---

## 4. AI BEHAVIOR & GUARDRAILS

### 4.1 Student Cognitive Profile

Implement a persistent student learning profile. Suggested fields: user identifier; subject; current knowledge level; mastered concepts; missing prerequisites; exact knowledge gaps; mathematical readiness; previously completed lessons; assessment results; preferred explanation depth; learning mode preferences.

The profile must evolve through actual interactions. Do not assume that a student who understands one subject is equally knowledgeable in another. Maintain subject-specific learning information. Allow users to manage their learning history and delete information.

### 4.2 Diagnostic interview evaluator

Implement a dedicated diagnostic evaluator. It must: generate relevant questions; evaluate responses; determine conceptual understanding; recognize misconceptions; adjust difficulty; identify missing prerequisites; produce a structured cognitive profile.

The default Study/Masterclass diagnostic should use conversational open-ended questions, not compulsory A/B/C/D questions. This is an explicit technical requirement. Optional multiple-choice assessment can be used in later knowledge tests. The diagnostic must remain short, adaptive, and relevant.

### 4.3 Three backend interaction strategies

- **ASK** - conversational and user-directed reasoning. The student directly specifies the desired depth. Do not force a diagnostic interview.
- **STUDY** - adaptive diagnostic and collaborative teaching. Perform the diagnostic interview, construct the cognitive profile, and coordinate the relevant engines.
- **INSTANT ANSWERS** - immediate reasoning and verification. Do not ask preliminary questions. Classify the problem and activate the necessary engines immediately.

Map these backend strategies to the four user-facing modes:

- Masterclass -> STUDY.
- Quick -> INSTANT ANSWERS.
- Theory -> ASK with conceptual/non-visual routing.
- Direct -> STUDY without the diagnostic phase, using the user's declared knowledge level.

### 4.4 Dual-channel response architecture

Every AI response must contain two synchronized channels.

**Channel 1: voice_script.** Human-readable spoken explanation. Natural conversational English, proper punctuation, clear sentence structure, no raw source code, no unreadable LaTeX, no Markdown tables, mathematical expressions converted into spoken language. Example: instead of reading a raw equation, say "E equals m c squared."

**Channel 2: visual_workspace.** Structured content displayed in the application: formatted text, headings, mathematical equations, LaTeX, scientific explanations, diagrams, images, Perplexity citations, calculation results, tables, Manim animation references, Three.js scene data, interactive parameter definitions, further reading.

Both channels must refer to the same answer and maintain logical consistency. Use typed JSON response schemas and validate every response before presenting it.

### 4.5 Complete AI system prompts

Implement complete, explicit system prompts inside the backend for:

1. Master Brain Router.
2. Diagnostic Interview Evaluator.
3. Student Cognitive Profile Generator.
4. Research and Source Evaluation Agent.
5. Mathematical Verification Agent.
6. Visualization Planning Agent.
7. Dual-Channel Response Synthesizer.

Do not leave their responsibilities implicit. Provide strict output schemas, validation rules, failure handling, and routing instructions. The Master Brain must be able to reconcile disagreements between AI models and deterministic computational results.

### 4.6 Anti-hallucination and research standards

Prioritize authoritative information. Preferred sources: NASA, ESA, MIT, Princeton University, other recognized universities, official scientific research institutions, peer-reviewed journals, original research publications, official technical documentation. Do not restrict research to these if another authoritative primary source is more appropriate.

For every important scientific claim: identify its source; provide citations when available; distinguish established findings from hypotheses; distinguish experimental results from theoretical predictions; identify outdated information; never invent research papers or citations.

Be especially careful with aerospace engineering, orbital mechanics, quantum mechanics, cosmology, mathematical physics, and propulsion.

---

## 5. LECTURE AND LEARNING EXPERIENCE

### 5.1 Structured lecture format

A Masterclass or Direct lecture should generally contain:

1. Introduction to the problem.
2. Identification of the relevant subject.
3. Required prerequisite concepts.
4. Fundamental definitions.
5. Governing scientific principles.
6. Mathematical equations.
7. Explanation of every important variable.
8. Step-by-step derivations.
9. Numerical examples.
10. Physical interpretations.
11. Relevant diagrams.
12. Relevant interactive simulations.
13. Practical applications.
14. Advanced extensions.
15. Summary of the knowledge acquired.
16. Assessment questions.

The lecture must adapt its complexity to the student. Do not blindly force every section into a simple question that does not require it.

### 5.2 Interactive lecture behavior

The student must be able to interrupt the explanation at any time. Examples: Explain this equation again. What does this variable mean? Why did you use this mathematical rule? Show me the derivation. Explain the diagram. Make the explanation simpler. Explain this at university level. Give me a more advanced explanation. Show another example. What happens if I change this value?

The AI must retain the context of the current lecture and understand which equation, diagram, variable, or paragraph the student is referring to.

### 5.3 Knowledge assessment

At the end of a suitable lesson, offer assessments. Support: multiple-choice, short-answer, essay-style, mathematical problem solving, voice answers, typed answers. Provide an appropriate response-length limit depending on subject and question. Do not force every subject into the same format. For mathematics, prioritize calculations and derivations. For history and geography, allow explanatory and essay-based responses. For engineering, include conceptual, numerical, and application-based assessments.

### 5.4 Voice interaction

Every learning mode must support text and voice input. The microphone must request operating-system permission when first needed. Implement: speech-to-text, voice recording, recording cancellation, transcription, error handling, text-to-speech, playback controls. Voice and text must work as alternative input methods. The application must remain usable when microphone permission is denied.

---

## 6. SOCIAL COMMUNICATION AND ACADEMIC COLLABORATION

This is a separate application subsystem. It must not be confused with the AI conversation history. It represents approximately 20% of the overall product and is intended for academic communication, research collaboration, and sharing educational work. Do not introduce unnecessary social-media features.

### 6.1 Social navigation

The main AI screen must provide a clearly accessible social messaging icon. Selecting it opens the social communication environment. Implement navigation for: conversations, user search, profiles, individual messaging, group messaging, shared learning materials.

### 6.2 First-time social experience

When a new user opens the messaging section: display an empty conversation state; provide a search control; allow search by unique username or user ID; display matching profiles; allow the user to open a profile; provide Message and Follow actions. Do not populate the conversation list with fabricated users.

### 6.3 User profiles

Each profile contains: profile photograph; display name; unique username or ID; biography; description; current profession or academic status; educational interests; research interests; following count; followers count; Follow action; Message action. Implement profile editing and appropriate privacy settings.

### 6.4 Individual messaging

Implement a real-time or near-real-time messaging system: individual conversations; message history; text messaging; appropriate attachment support; message timestamps; delivery status where supported; conversation search; persistent storage; loading and empty states; error recovery. Use a secure backend messaging architecture.

### 6.5 Group communication

Allow users to create academic discussion groups. Maximum membership: 200 profiles per group. Implement: group creation, naming, descriptions, member invitations, member management, group messaging, shared learning sessions, appropriate permissions. Enforce the 200-member limit on the backend, not merely in the UI.

### 6.6 Sharing an entire AI learning session

A student may complete an advanced academic problem and want to share the entire learning experience with a friend. The share action must support the complete learning session: original user question; diagnostic interview where appropriate; AI explanations; mathematical derivations; equations; research citations; two-dimensional diagrams; three-dimensional simulation references; simulation configuration and parameters; lecture content; assessment questions; relevant responses.

When the student selects Share:

1. Open the social sharing interface.
2. Allow the student to search for a username or ID.
3. Display the selected person's profile.
4. Allow the student to open the messaging destination.
5. Present a confirmation asking whether to share the selected learning session.
6. Provide Yes and Cancel actions.
7. On confirmation, create a shared learning-session reference and send it.
8. Notify the recipient.
9. Allow the recipient to open and explore the shared session.

The recipient must be able to view the actual shared educational material. Do not transmit enormous raw simulation files unnecessarily. Use secure, persistent asset references and access-controlled storage. Implement sharing permissions and protect private information.

---

## 7. VISUAL IDENTITY, COLOUR AND INTERFACE DESIGN

### 7.1 Strict black-and-white visual identity

The primary application design must be monochromatic. Light mode: light background, dark text, appropriate contrast. Dark mode: dark background, light text, appropriate contrast. The application must respond to the device's operating-system appearance settings.

Do not introduce decorative coloured CSS themes, unnecessary gradients, or excessive colour accents. Use colour only when functionally necessary, such as accessible status indicators or meaningful data visualization. Scientific simulations may use scientifically useful colour coding. The overall interface must remain clean, restrained, and professional.

### 7.2 Mobile-first design

Android and iOS must be first-class targets. Requirements: responsive screen layouts; safe-area handling; keyboard-aware layouts; no horizontal overflow; no cut-off buttons; no inaccessible controls; touch-friendly interaction areas; smooth scrolling; correct orientation handling; efficient rendering; appropriate memory management. Do not design exclusively for desktop and scale it down.

### 7.3 Existing visual references

I will provide screenshots of the interfaces I want. Inspect every provided reference image and translate the visible design into: component hierarchy, navigation placement, spacing, input placement, interaction behavior, visual proportions, responsive behavior. Treat screenshots as design references, not permission to copy protected branding or proprietary assets.

---

## 8. TECHNOLOGY CLASSIFICATION AND IMPLEMENTATION RESPONSIBILITIES

| Technology | Category | Responsibility |
|---|---|---|
| React Native | Mobile framework | Native application interface |
| Expo | Development ecosystem | Mobile development and deployment |
| TypeScript | Programming language | Main application logic |
| JavaScript | Programming language | Interactive application and visualization logic |
| HTML | Markup language | Web-compatible interface structure where needed |
| CSS | Styling language | Web presentation and styling |
| React Native Web | Compatibility framework | Browser-based application support |
| Expo Router | Navigation framework | Application navigation |
| Python | Programming language | AI orchestration and backend |
| FastAPI | Backend framework | Application API |
| Ollama | AI runtime | Local model inference |
| GPT-OSS | AI model family | Deep reasoning |
| Perplexity API | External AI service | Live research |
| Google AI / Gemini | AI service and models | Optional complementary AI processing |
| SciPy | Scientific library | Numerical computation |
| C++ | Programming language | High-performance computation |
| Manim | Animation framework | Mathematical animation |
| Three.js | 3D rendering library | Interactive 3D simulation |
| EAS | Cloud build service | Android and iOS builds |

Do not treat these technologies as interchangeable.

**Integration architecture.** The React Native application must communicate with the Python backend through secure APIs. The backend must communicate with the appropriate AI and computational services. Three.js must be integrated into an appropriate rendering surface compatible with the selected mobile architecture.

Do not assume that ordinary browser HTML/CSS/JavaScript can simply be inserted into a React Native application without a deliberate integration strategy. Use native components for the main mobile interface. Use React Native Web for browser compatibility when appropriate. If a specialized web-based visualization surface is required, integrate it deliberately without turning the entire mobile application into a generic WebView.

---

## 9. BACKEND, DATABASE AND SECURITY

Implement the complete supporting backend. Required responsibilities: authentication; user management; conversation storage; cognitive profiles; learning history; diagnostic session state; AI orchestration; research results; simulation metadata; asset storage; individual messaging; group messaging; session sharing.

Select an appropriate persistent database and storage architecture. Use authenticated API requests. Protect user information.

**API key protection.** Never expose private API keys in React Native bundles, JavaScript source files, HTML, CSS, public configuration files, or public GitHub repositories. Keep private keys in backend environment variables or a secrets-management system. The backend must perform authenticated external AI requests.

Implement: request validation, rate limiting, timeouts, retries, error handling, secure logging, input validation, file validation, access controls.

Public APIs such as NASA open-data services may be accessed through standard fetch requests when appropriate. Handle network failures gracefully. Do not fabricate successful API responses.

---

## 10. PERFORMANCE AND RELIABILITY

Design for real users rather than a single demonstration. Priorities: fast startup; responsive conversation interface; efficient AI request routing; controlled parallel computation; efficient 3D rendering; asset caching; memory management; background task handling; network failure recovery; persistent session state.

Avoid running unnecessarily expensive AI models. Use model selection based on task complexity. Use caching where appropriate. Preserve the current conversation when the application is temporarily interrupted. Do not allow a failed visualization request to destroy an otherwise successful lecture. Provide graceful fallbacks for unavailable engines.

---

## 11. MOBILE APPLICATION AND PUBLIC WEB DEPLOYMENT

### 11.1 Primary distribution: native Android and iOS

Use React Native and Expo. Prepare: Android application; iOS application; application icons; splash screens; app branding; production configurations; EAS build profiles; Android production build; iOS production build. Prepare for Google Play Console and Apple App Store Connect. Do not claim that an app has been published unless the actual publishing process has been completed.

### 11.2 Browser-based application

Where supported, provide a browser-compatible application through React Native Web or an appropriate web implementation. The web version must be a real functioning application, not a static landing page.

### 11.3 PWA compatibility

If the web version is deployed as a PWA, provide: valid manifest.json; application name; short name; icons; theme configuration; display mode standalone; service worker; appropriate offline caching; mobile responsiveness; HTTPS support. Offline functionality must be realistic. Do not claim that AI inference, external research, or cloud messaging works offline unless the necessary local functionality exists.

### 11.4 Permanent public hosting

Prepare for deployment to a permanent public HTTPS hosting platform. Evaluate Vercel, Netlify, GitHub Pages for compatible static web components, and appropriate backend hosting providers. A static hosting provider must not be presented as a host for a Python backend requiring persistent server execution. Separate frontend hosting from backend hosting when necessary. Provide beginner-friendly deployment instructions that work through a mobile browser.

I want: project repository preparation; hosting setup; environment variable configuration; frontend deployment; backend deployment; database configuration; domain or hosting URL verification; HTTPS verification; public access testing.

The final web deployment must produce a genuine public HTTPS URL, not a temporary preview link or a private AI-builder artifact.

### 11.5 Web-to-app packaging

Evaluate PWABuilder or Median.co where appropriate. Preserve the distinction between a genuine React Native native application, a PWA, and a WebView-based wrapper. The primary implementation must remain a genuine React Native application. The PWA/wrapper pathway may serve as an additional distribution option. Do not replace the primary native architecture with a WebView merely because packaging a website is easier. Explain any unavoidable distribution trade-offs.

---

## 12. COMPLETE IMPLEMENTATION AND DELIVERY REQUIREMENTS

Work incrementally, but maintain the overall product vision.

- **Phase 1 - Environment preparation.** Inspect the environment and install the required dependencies.
- **Phase 2 - Application architecture.** Establish the mobile application, backend, database, navigation, and API architecture.
- **Phase 3 - Main learning interface.** Build the AI interface and all four learning modes.
- **Phase 4 - AI organ system.** Integrate Python orchestration, Ollama, GPT-OSS, Perplexity, Google AI where appropriate, SciPy, and C++.
- **Phase 5 - Educational engine.** Implement diagnostics, cognitive profiling, lectures, assessments, and dual-channel responses.
- **Phase 6 - Visualization engine.** Implement the 2D diagram system, Manim animation pipeline, and interactive Three.js simulations.
- **Phase 7 - Social system.** Implement authentication, profiles, following, messaging, groups, and complete learning-session sharing.
- **Phase 8 - Security and performance.** Implement secure storage, API protection, testing, caching, and error recovery.
- **Phase 9 - Production readiness.** Configure native builds, web deployment, PWA compatibility, and public hosting.
- **Phase 10 - Verification.** Test the complete user journey.

Test the following scenarios:

- A new user opens the application.
- A student submits a simple conceptual question.
- A student submits an advanced engineering problem.
- A student completes the diagnostic interview.
- A student skips the diagnostic interview.
- A student requests an instant answer.
- A student requests a theoretical explanation.
- A student requests a 2D diagram.
- A student opens an interactive 3D simulation.
- A student adjusts simulation variables.
- A student interrupts a lecture.
- A student asks about an equation.
- A student submits a voice question.
- A student uploads a document.
- A student completes an assessment.
- A student shares a complete learning session.
- A recipient opens the shared session.
- Two users communicate privately.
- A group reaches its 200-member limit.
- The application loses internet connectivity.
- An AI provider becomes unavailable.
- A visualization engine fails.
- The application is reopened after interruption.

Do not mark a feature complete simply because its screen exists. Verify its actual behavior.

---

## 13. FINAL PRIORITY AND FALLBACK PROTOCOL

Hierarchy:

1. Preserve the core educational experience.
2. Preserve the Python Brain and collaborative AI architecture.
3. Preserve mathematical correctness and interactive scientific visualization.
4. Preserve the four distinct learning modes.
5. Preserve social communication and complete learning-session sharing.
6. Preserve Android and iOS distribution readiness.
7. Preserve the public web/PWA deployment pathway.

If one technology cannot be integrated, replace only that technology with the closest suitable alternative. If one external API is unavailable, implement a compatible adapter and preserve the interface for future integration. If a particular model cannot run in the available cloud environment, select a compatible hosted or locally supported model. If a feature requires credentials, prepare the complete integration and clearly identify the credentials needed. Never invent them.

Do not let one unavailable component prevent the rest of the application from being built. Do not fabricate functionality to make the project appear complete.

---

## 14. FINAL OUTPUT EXPECTATIONS

The final deliverable must be a complete, integrated application: a functioning React Native application; a complete AI learning interface; four functional learning modes; a Python orchestration backend; integrated AI model adapters; mathematical computation; research integration; interactive 2D diagrams; interactive 3D simulations; mathematical animations; voice and text interaction; persistent learning history; student cognitive profiles; academic assessments; user profiles; individual messaging; group messaging; complete learning-session sharing; secure backend infrastructure; production-oriented configuration; Android and iOS build readiness; browser-compatible deployment where supported; a permanent public HTTPS deployment pathway.

Do not stop after producing the architecture. Do not stop after creating the interface. Do not stop after demonstrating a single AI response. Continue integrating and testing the actual features.

If the environment cannot perform a particular deployment or external account action, prepare everything possible and provide the exact remaining user action.

THE FINAL PRODUCT IS THE APPLICATION ITSELF, NOT A DESCRIPTION OF THE APPLICATION AND NOT A COLLECTION OF UNCONNECTED PROGRAMS.

Begin by inspecting the existing project and available development environment. Then establish the required dependencies and proceed with the complete implementation.

---

# OVERRIDING DEVELOPMENT DIRECTIVE - Absolute Application Completion & Technology Replacement Protocol

## 1. Primary Objective

Your ultimate responsibility is to build and deliver the complete, functional application described above. The application and its intended functionality are the priority. The specified technologies are tools, not restrictions. You must not abandon development simply because a particular technology, AI model, framework, library, API or service encounters technical difficulties.

## 2. Technology Failure & Automatic Replacement

If any specified technology creates problems such as installation failures or dependency conflicts; incompatibility with other technologies or the development environment; unavailable models, APIs, hardware or computing resources; performance, memory, security or stability issues; integration or deployment failures - follow this procedure:

1. Identify the problem and attempt to resolve it.
2. If it cannot reasonably be resolved, replace the problematic component with the closest reliable alternative.
3. Modify the architecture when necessary to support that alternative.
4. Preserve the original feature and its intended functionality.
5. Integrate and test the replacement.
6. Continue developing the application.

You have explicit permission to install, modify, replace or remove individual technologies when necessary. Do not wait for my approval for routine technical substitutions.

## 3. Preserve the Application's Core Features

Technology replacement must not become an excuse to remove important functionality. Preserve: four AI learning modes and adaptive personalized teaching; multi-engine AI coordination and intelligent task routing; advanced mathematics, scientific computation and verification; reliable research with authoritative sources and citations; 2D diagrams, interactive 3D simulations and animations; voice and text interaction; interactive lectures, follow-up questions and assessments; social profiles, individual/group messaging and complete learning-session sharing; the intended user interface and experience; genuine React Native applications for Android and iOS, with web support where required.

If the original technology cannot deliver a feature, implement that feature using another suitable technology. Do not silently downgrade an interactive feature into a static demonstration.

## 4. Continuous Development

Work incrementally. If one component is blocked, continue developing other independent components while finding an alternative. Do not stop the entire project because one integration fails. Inspect the existing project before modifying it, preserve working components, test integrations and resolve errors systematically.

## 5. Actual Deliverable

My objective is the completed application, not merely code snippets, isolated scripts, technical explanations, static mockups or disconnected prototypes. Build, integrate and test the actual application as far as the available environment permits. Be transparent about what works, what has been tested, what remains incomplete and which technologies have been replaced. Never claim that something works unless it has been verified.

## 6. Final Non-Negotiable Rule

When a specified technology conflicts with successful application development, prioritize the application. When a technology fails, replace the technology - not the intended functionality. When the original architecture becomes impractical, adapt the architecture - not the application's vision.

THE TECHNOLOGY IS REPLACEABLE. THE APPLICATION'S VISION IS THE PRIORITY.

This directive overrides conflicting implementation preferences in the original Master Engineering Prompt, while respecting genuine technical, security, legal and platform limitations.
