"""Cited assistant answers about published DOA varieties."""
import re

from fastapi import HTTPException

from agent.conversation_fields import RESET
from agent.farmer_knowledge import clarify, context_from, result
from profit_engine.doa_api import variety_reference

TOOL = "doa_variety_reference"


def _mentions_variety(message, name):
    parts = re.findall(r"[^\W_]+", name.casefold())
    if not parts:
        return False
    # Handle the common "Bg 360" / "Bg360" spelling while keeping word boundaries.
    pattern = r"(?<!\w)" + r"[\s-]*".join(map(re.escape, parts)) + r"(?!\w)"
    return bool(re.search(pattern, message.casefold()))


def answer_doa_reference(message, history, language="en"):
    text = message.casefold()
    explicit_source = re.search(r"\b(doa|cropix|official|department of agriculture)\b", text)
    variety_topic = re.search(r"\b(variet\w*|cultivars?|matur\w*|seed (?:rate|requirement))\b|ප්‍රභේද|බීජ", text)
    if not (explicit_source and variety_topic):
        return None
    if re.search(r"\b(costs?|pric\w*|stock|available to buy|suited|suitable|best|recommend\w*)\b", text):
        return None

    messages = [*history[-6:], message]
    for index, item in enumerate(messages):
        if RESET.search(item):
            messages = messages[index:]
    context = context_from(messages)
    crop = context.get("crop")
    if not crop:
        return clarify("Which crop should I look up in the Department of Agriculture variety catalogue?",
                       TOOL, context, language)
    try:
        data = variety_reference(crop)
    except HTTPException as error:
        if error.status_code != 503:
            raise
        return None  # Keep the existing calendar answers available during outages.

    varieties = data["varieties"]
    if not varieties:
        return None
    snapshot = data["source"]
    source = {"id": "doa-crop-details", "title": "Department of Agriculture · Crop details",
              "url": snapshot["documentation"], "retrieved_at": snapshot["retrieved_at"]}
    names = [row["name"] for row in varieties]
    matches = [row for row in varieties if _mentions_variety(message, row["name"])]
    named = matches[0] if len(matches) == 1 else None
    fields = []
    if named:
        heading = f"{named['name']} · {crop} · DOA variety reference"
        if named["maturity"]:
            fields.append(f"Published maturity field: {named['maturity']}.")
        if named["bearing_days"] is not None:
            fields.append(f"Published bearing period: {named['bearing_days']:g} days.")
        if named["seed_requirement"]:
            fields.append(f"Published seed requirement: {named['seed_requirement']}.")
        elif re.search(r"\bseed\b|බීජ", text):
            fields.append("This variety record leaves the seed requirement blank. Check the crop calendar for a relevant reference.")
        if not fields:
            fields = ["This record has no published maturity, bearing period or seed requirement."]
    else:
        heading = f"{len(varieties)} {crop} varieties in the DOA catalogue"
        fields = ["Examples: " + ", ".join(names[:8]) + ".",
                  "Name a variety to check its published maturity or seed requirement."]
    note = "Check that the published variety and planting method match your field."
    if snapshot["stale"]:
        note += " Showing previously retrieved DOA data."
    return result("\n".join([heading, *fields, note]), TOOL,
                  facts={"points": fields, "note": note, "stale": snapshot["stale"],
                         "variety": named["name"] if named else None},
                  sources=[source], context=context, language=language)
