"""Adaptive 16-part lecture generator and anchored interruption handler."""

from __future__ import annotations

from typing import Any

from apollon_schemas import (
    AssessmentQuestion,
    CognitiveProfile,
    InterruptContext,
    LearningMode,
    WorkspaceBlock,
)


def build_adaptive_lecture_blocks(
    *,
    mode: LearningMode,
    subject: str,
    topic: str,
    user_text: str,
    profile: CognitiveProfile | None,
    reasoning_text: str,
    scipy_payload: dict[str, Any] | None,
    cpp_payload: dict[str, Any] | None,
    assessment_question: AssessmentQuestion | None,
    visuals_enabled: bool,
) -> tuple[list[WorkspaceBlock], str]:
    """Generate adaptive lecture blocks following spec §5.1 without forcing unneeded sections."""
    level = profile.current_knowledge_level if profile else "intermediate"
    gaps = [g.topic.replace("_", " ") for g in (profile.exact_knowledge_gaps if profile else [])]
    blocks: list[WorkspaceBlock] = []

    if mode == "quick":
        blocks.append(
            WorkspaceBlock(
                id="blk_1",
                type="heading",
                section_index=1,
                content={"text": f"{topic} — Quick Answer", "level": 2},
            )
        )
        blocks.append(
            WorkspaceBlock(
                id="blk_6",
                type="markdown",
                section_index=6,
                interruptible_label="Direct Explanation",
                content={"text": reasoning_text},
            )
        )
        if scipy_payload:
            blocks.append(_scipy_calc_block(scipy_payload))
        voice = f"Quick answer for {topic}: {reasoning_text[:180]}"
        return blocks, voice

    if mode == "theory":
        blocks.extend(
            [
                WorkspaceBlock(
                    id="blk_1",
                    type="heading",
                    section_index=1,
                    content={"text": f"{topic} — Conceptual Theory", "level": 2},
                ),
                WorkspaceBlock(
                    id="blk_4",
                    type="markdown",
                    section_index=4,
                    interruptible_label="Foundations & Definitions",
                    content={
                        "text": (
                            f"**Subject:** {subject.replace('_', ' ').title()}\n\n{reasoning_text}"
                        )
                    },
                ),
                WorkspaceBlock(
                    id="blk_10",
                    type="markdown",
                    section_index=10,
                    interruptible_label="Conceptual Interpretation",
                    content={
                        "text": (
                            "Theory mode uses non-visual routing (no forced 3D rendering). "
                            "Ask to go deeper into primary historical sources, formal axioms, "
                            "or real-world institutional examples."
                        )
                    },
                ),
            ]
        )
        voice = (
            f"In Theory mode for {topic}, let us examine the core concepts "
            "without visual distraction."
        )
        return blocks, voice

    # Masterclass / Direct adaptive 16-part lecture
    is_advanced = level in ("university", "advanced_research")
    readable_sub = subject.replace("_", " ").title()

    blocks.extend(
        [
            WorkspaceBlock(
                id="blk_s1",
                type="heading",
                section_index=1,
                content={
                    "text": f"1. Introduction & Subject: {topic} ({readable_sub})",
                    "level": 2,
                },
            ),
            WorkspaceBlock(
                id="blk_s3",
                type="markdown",
                section_index=3,
                interruptible_label="Prerequisites & Calibration",
                content={
                    "text": (
                        f"**Calibrated Level:** `{level}`"
                        + (f" · **Targeted Gaps:** {', '.join(gaps)}" if gaps else "")
                        + "\n\nWe connect foundational laws to the governing physics and math."
                    )
                },
            ),
            WorkspaceBlock(
                id="blk_s4",
                type="markdown",
                section_index=4,
                interruptible_label="Definitions & Governing Principles",
                content={"text": f"**4–5. Definitions & Governing Principles:** {reasoning_text}"},
            ),
            WorkspaceBlock(
                id="blk_s6",
                type="equation",
                section_index=6,
                interruptible_label="Governing Equation",
                content=_equation_for_subject(subject, topic),
            ),
            WorkspaceBlock(
                id="blk_s8",
                type="derivation_step",
                section_index=8,
                interruptible_label="Step-by-Step Derivation",
                content={
                    "title": "7–8. Variables & Step-by-Step Derivation",
                    "steps": _derivation_steps(subject, is_advanced),
                },
            ),
        ]
    )

    if scipy_payload:
        blocks.append(_scipy_calc_block(scipy_payload))

    if cpp_payload and cpp_payload.get("backend"):
        blocks.append(
            WorkspaceBlock(
                id="blk_s10_cpp",
                type="markdown",
                section_index=10,
                interruptible_label="Numerical Trajectory Verification",
                content={
                    "text": (
                        f"**10. Physical Interpretation (`{cpp_payload['backend']}`):** "
                        f"Final radius `{cpp_payload.get('final_radius_m')} m`, speed "
                        f"`{cpp_payload.get('final_speed_m_s')} m/s`, energy drift "
                        f"`{cpp_payload.get('energy_drift_rel', 0):.2e}`."
                    )
                },
            )
        )
    else:
        blocks.append(
            WorkspaceBlock(
                id="blk_s10",
                type="markdown",
                section_index=10,
                interruptible_label="Physical Interpretation",
                content={
                    "text": (
                        "**10. Physical Interpretation:** Balance between potential gradient and "
                        "kinetic energy dictates how trajectories and rates evolve across space."
                    )
                },
            )
        )

    if visuals_enabled:
        blocks.append(
            WorkspaceBlock(
                id="blk_s11",
                type="markdown",
                section_index=11,
                interruptible_label="Visualizations (Phase 5)",
                content={
                    "text": (
                        "**11–12. Diagrams & 3D Simulations:** Interactive 2D diagram annotations "
                        "and Three.js equation-bound simulations attach in Phase 5."
                    )
                },
            )
        )

    blocks.append(
        WorkspaceBlock(
            id="blk_s13",
            type="markdown",
            section_index=13,
            interruptible_label="Applications & Summary",
            content={
                "text": (
                    "**13–15. Practical Applications & Summary:** "
                    + (
                        "Extensions include perturbations, non-impulsive burns, and sensitivities. "
                        if is_advanced
                        else ""
                    )
                    + f"You can tap any section above to interrupt and ask for a simpler view, "
                    f"variable breakdown, or deeper derivation for '{user_text[:70]}'."
                )
            },
        )
    )

    if assessment_question is not None:
        blocks.append(
            WorkspaceBlock(
                id="blk_s16",
                type="assessment_prompt",
                section_index=16,
                interruptible_label="End-of-Lecture Assessment",
                content={
                    "question_id": assessment_question.id,
                    "subject": assessment_question.subject,
                    "topic": assessment_question.topic,
                    "format": assessment_question.format,
                    "prompt": assessment_question.prompt,
                    "options": assessment_question.options,
                    "expected_unit": assessment_question.expected_unit,
                    "max_length_chars": assessment_question.max_length_chars,
                    "rubric_hint": assessment_question.rubric_hint,
                },
            )
        )

    voice_script = (
        f"Here is your {level} level lecture on {topic}. We begin from your prerequisites, "
        f"establish the governing physical equation, walk through the derivation step by step, "
        f"verify the numbers with SciPy, and conclude with a short check on your understanding. "
        f"Interrupt anytime by tapping any equation or explanation."
    )
    return blocks, voice_script


def build_interruption_blocks(
    *,
    interrupt: InterruptContext,
    user_text: str,
    profile: CognitiveProfile | None,
) -> tuple[list[WorkspaceBlock], str]:
    """Respond with full context of the equation, diagram, or paragraph being interrupted."""
    level = profile.current_knowledge_level if profile else "intermediate"
    action_label = {
        "simpler": "Simpler Intuitive Explanation",
        "deeper": "Rigorous University-Level Depth",
        "variable": "Variable & Unit Breakdown",
        "derivation": "Detailed Derivation Steps",
        "example": "Concrete Worked Example",
        "ask": "Targeted Clarification",
    }[interrupt.action]

    excerpt = interrupt.excerpt[:260]
    blocks = [
        WorkspaceBlock(
            id="blk_int_head",
            type="heading",
            section_index=1,
            content={"text": f"{action_label}: {interrupt.target_label}", "level": 2},
        ),
        WorkspaceBlock(
            id="blk_int_ctx",
            type="markdown",
            section_index=5,
            interruptible_label=interrupt.target_label,
            content={
                "text": (
                    f"**Focused on `{interrupt.target_type}` ({interrupt.target_block_id}):** "
                    f"_{excerpt}_\n\n"
                    f"**Your Question:** {user_text}\n\n"
                    f"**Tailored Answer (level: `{level}`):** "
                    + _interruption_explanation(interrupt.action, interrupt.target_label)
                )
            },
        ),
    ]
    voice = (
        f"Pausing the main lecture to clarify {interrupt.target_label}. "
        + _interruption_explanation(interrupt.action, interrupt.target_label)
    )
    return blocks, voice


def _interruption_explanation(action: str, label: str) -> str:
    if action == "simpler":
        return (
            f"Think of {label} as a balance sheet: raising the input velocity or energy pushes "
            "the trajectory outward, while stronger attraction pulls it tighter."
        )
    if action == "deeper":
        return (
            f"At university depth, {label} follows from integrating the conservative central force "
            "field and enforcing conservation of specific angular momentum."
        )
    if action == "variable":
        return (
            f"Every symbol in {label} carries strict SI units: meters for radius, "
            "meters per second for velocity, and cubic meters per second squared for mu."
        )
    if action == "derivation":
        return (
            f"To derive {label}, start from F equals m a, dot with velocity dr/dt, "
            "and integrate with respect to time to isolate kinetic plus potential energy."
        )
    if action == "example":
        return (
            f"For a concrete check on {label}, substituting low Earth orbit radius "
            "6,678 kilometers gives circular speed near 7.73 kilometers per second."
        )
    return f"Addressing your question directly within the context of {label}."


def _scipy_calc_block(sp: dict[str, Any]) -> WorkspaceBlock:
    return WorkspaceBlock(
        id="blk_s9",
        type="calculation_result",
        section_index=9,
        interruptible_label="SciPy Numerical Example",
        content={
            "problem_kind": sp.get("problem_kind"),
            "value": sp.get("value"),
            "unit": sp.get("unit"),
            "method": sp.get("method"),
            "details": sp.get("details", {}),
            "assumptions": sp.get("assumptions", []),
        },
    )


def _equation_for_subject(subject: str, topic: str) -> dict[str, Any]:
    if "aerospace" in subject or "orbit" in topic.lower():
        return {
            "latex": r"v^2 = \mu \left(\frac{2}{r} - \frac{1}{a}\right)",
            "plain_spoken": (
                "v squared equals mu times open parenthesis two over r minus one over a"
            ),
            "variables": [
                {"symbol": "v", "meaning": "orbital speed", "unit": "m/s"},
                {
                    "symbol": "mu",
                    "meaning": "standard gravitational parameter (GM)",
                    "unit": "m^3/s^2",
                },
                {"symbol": "r", "meaning": "instantaneous orbital radius", "unit": "m"},
                {"symbol": "a", "meaning": "semi-major axis", "unit": "m"},
            ],
        }
    return {
        "latex": r"\frac{d\mathbf{p}}{dt} = \mathbf{F}_{\text{net}}",
        "plain_spoken": "the time rate of change of momentum p equals the net applied force F",
        "variables": [
            {"symbol": "p", "meaning": "momentum vector", "unit": "kg*m/s"},
            {"symbol": "F", "meaning": "net force vector", "unit": "N"},
        ],
    }


def _derivation_steps(subject: str, is_advanced: bool) -> list[str]:
    steps = [
        "1. State the conservation law (mechanical energy = kinetic + potential).",
        "2. Express potential energy in consistent SI units.",
        "3. Rearrange algebraically for the unknown velocity or range.",
    ]
    if is_advanced:
        steps.append(
            "4. Verify boundary limits as r -> infinity and check dimensional consistency."
        )
    return steps
