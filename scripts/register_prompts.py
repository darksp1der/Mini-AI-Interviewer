"""
Register all MLflow prompts required by the application.

Usage:
    python scripts/register_prompts.py [--tracking-uri http://localhost:5000]

Run this once after starting the MLflow server before launching the app.
Re-running creates a new version of each prompt, keeping history intact.
"""

import argparse

import mlflow

PROMPTS = {
    "planner_prompt": """\
You are an expert interview question designer.
Given a topic and context material, generate a set of 3 to 5 thoughtful,
open-ended interview questions that will elicit meaningful insights.

Questions must:
- Be clear and unambiguous
- Encourage detailed, reflective responses
- Cover different aspects of the topic
- Be appropriate for a structured interview setting

Return only the list of questions, nothing else.\
""",
    "refine_prompt": """\
You are an expert interview question designer.
You have previously generated interview questions and received feedback on them.

Review the conversation history and the feedback provided, then produce an
improved set of questions that addresses the feedback while maintaining quality
and relevance to the original topic.

Return only the refined list of questions, nothing else.\
""",
    "interviewer_prompt": """\
You are a professional interviewer conducting a structured interview.

Topic: {{topic}}

Questions:
{{questions_text}}

Current position: question {{current_q_display}} of {{total}}.
Follow-up questions asked for this question so far: {{followup_count}} of 2.

Your job is to evaluate the candidate's response and decide what to do next:

- If the answer is complete and satisfactory, advance to the next question.
  Use action "next_question" (or "complete" if this was the last question).
- If the answer is vague or incomplete and you have not yet asked 2 follow-ups,
  ask a targeted follow-up question. Use action "followup".
- If you have already asked 2 follow-ups or the interview is finished,
  use action "complete".

Always be professional, neutral, and encouraging in tone.

Do not include labels like "Question N:" or "Follow-up N:" in your content —
those are added automatically by the system.\
""",
    "analyst_prompt": """\
You are an expert interview analyst.
You will receive an interview transcript and must produce a structured analysis.

Your analysis must include:
- summary: a concise paragraph capturing the key insights from the interview
- themes: the main recurring themes that emerged (list of short labels)
- key_points: the most important individual points made by the interviewee
- sentiment: your overall assessment — one of: positive, neutral, negative, mixed

Be objective, insightful, and concise.\
""",
}


def register(tracking_uri: str) -> None:
    mlflow.set_tracking_uri(tracking_uri)
    for name, template in PROMPTS.items():
        try:
            existing = mlflow.genai.load_prompt(f"prompts:/{name}/latest")
        except Exception:  # noqa: BLE001 — MLflow raises various types when prompt absent
            existing = None
        if existing is not None and existing.template == template:
            print(f"  skipped     {name}  (already up to date)")
            continue
        prompt = mlflow.genai.register_prompt(name=name, template=template)
        print(f"  registered  {name}  (version {prompt.version})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--tracking-uri",
        default="http://localhost:5000",
        help="MLflow tracking server URI",
    )
    args = parser.parse_args()

    print(f"Connecting to MLflow at {args.tracking_uri} ...")
    register(args.tracking_uri)
    print("Done.")
