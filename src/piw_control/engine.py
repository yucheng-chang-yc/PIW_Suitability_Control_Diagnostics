"""PIW questionnaire scoring, protective-rule resolution, and risk-level eligibility tracing.

This module preserves the anonymised PIW mechanism used by the portfolio reconstruction.
It validates rule references before evaluation and returns a human-readable decision trace.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import copy
from typing import Any, Mapping, Sequence

import yaml


class PIWEngineError(ValueError):
    """Raised when questionnaire input or configuration is invalid."""


@dataclass(frozen=True)
class TriggeredRule:
    rule_id: str
    outcome_piw: int
    provenance: str
    normative_basis: str
    implementation_basis: str
    public_source_refs: tuple[str, ...]


@dataclass(frozen=True)
class DecisionResult:
    raw_score: float
    initial_piw: int
    final_piw: int
    question_scores: dict[str, float]
    triggered_rules: tuple[TriggeredRule, ...]
    status_actions: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["triggered_rules"] = [asdict(item) for item in self.triggered_rules]
        payload["status_actions"] = list(self.status_actions)
        return payload

    def is_risk_level_eligible(self, product_risk_level: int) -> bool:
        """Return whether the product risk level is within the final PIW ceiling.

        This method covers the risk-level dimension only. It does not claim to implement
        a complete product-suitability matrix.
        """
        if product_risk_level not in range(1, 7):
            raise PIWEngineError("product_risk_level must be an integer from 1 to 6")
        return product_risk_level <= self.final_piw


class PIWEngine:
    """Configuration-driven PIW decision engine."""

    RESOLUTION_POLICY = "outcomes_evaluated_from_initial_then_minimum_selected"
    ALLOWED_NORMATIVE_BASES = frozenset({
        "general_suitability_regulatory_baseline",
        "product_specific_regulatory_context",
        "fair_treatment_context",
        "product_specific_and_fair_treatment_context",
        "legal_and_product_specific_context",
        "external_legal_context_dependency",
        "reconstructed_operational_practice",
        "portfolio_design",
    })
    ALLOWED_IMPLEMENTATION_BASES = frozenset({
        "operationalised_scoring",
        "operationalised_scoring_and_aggregation",
        "operationalised_threshold",
        "operationalised_control",
        "declarative_status_action",
        "external_context_input",
        "synthetic_design",
    })

    def __init__(
        self,
        questionnaire_config: str | Path | Mapping[str, Any],
        rules_config: str | Path | Mapping[str, Any],
    ) -> None:
        self.questionnaire = self._load_config(questionnaire_config)
        self.rules = self._load_config(rules_config)
        self._validate_config()
        self._questions = {
            question["id"]: question for question in self.questionnaire["questions"]
        }
        self._option_scores = {
            question_id: {
                option["id"]: float(option["score"])
                for option in question["options"]
            }
            for question_id, question in self._questions.items()
        }
        self._registered_flags = frozenset(self.rules["flag_registry"])

    @staticmethod
    def _load_config(source: str | Path | Mapping[str, Any]) -> dict[str, Any]:
        if isinstance(source, Mapping):
            return copy_mapping(source)
        path = Path(source)
        if not path.exists():
            raise PIWEngineError(f"Configuration file not found: {path}")
        with path.open("r", encoding="utf-8") as handle:
            loaded = yaml.safe_load(handle)
        if not isinstance(loaded, dict):
            raise PIWEngineError(f"Configuration must be a mapping: {path}")
        return loaded

    def _validate_config(self) -> None:
        questions = self.questionnaire.get("questions")
        if not isinstance(questions, list) or not questions:
            raise PIWEngineError("Questionnaire must define a non-empty questions list")
        question_ids = [question.get("id") for question in questions]
        if len(set(question_ids)) != len(question_ids):
            raise PIWEngineError("Question IDs must be unique")
        if self.questionnaire.get("q9_aggregation") != "max_selected_score":
            raise PIWEngineError("Only max_selected_score is supported for Q9")
        if self.rules.get("resolution") != self.RESOLUTION_POLICY:
            raise PIWEngineError(
                "Unsupported rule-resolution policy: "
                f"{self.rules.get('resolution')!r}; expected {self.RESOLUTION_POLICY!r}"
            )

        basis_records: list[tuple[str, Mapping[str, Any]]] = []
        for question in questions:
            basis_records.append((f"question:{question.get('id')}", question.get("basis")))
        basis_records.append(("questionnaire:piw_bands", self.questionnaire.get("piw_bands_basis")))
        basis_records.append(("questionnaire:q9_aggregation", self.questionnaire.get("q9_aggregation_basis")))
        for rule in self.rules.get("rules", []):
            basis_records.append((f"rule:{rule.get('id')}", rule.get("basis")))
        for rule in self.rules.get("status_rules", []):
            basis_records.append((f"status_rule:{rule.get('id')}", rule.get("basis")))
        basis_records.append(("rules:special_cap_4_mapping", self.rules.get("special_cap_4_mapping_basis")))
        basis_records.append(("rules:risk_level_eligibility", self.rules.get("risk_level_eligibility_basis")))

        registry_for_basis = self.rules.get("flag_registry", {})
        if isinstance(registry_for_basis, Mapping):
            for flag_id, spec in registry_for_basis.items():
                basis_records.append((f"flag:{flag_id}", spec.get("basis") if isinstance(spec, Mapping) else None))

        for label, basis in basis_records:
            if not isinstance(basis, Mapping):
                raise PIWEngineError(f"Missing basis mapping for {label}")
            normative = basis.get("normative")
            implementation = basis.get("implementation")
            refs = basis.get("public_source_refs")
            if normative not in self.ALLOWED_NORMATIVE_BASES:
                raise PIWEngineError(f"Unsupported normative basis for {label}: {normative!r}")
            if implementation not in self.ALLOWED_IMPLEMENTATION_BASES:
                raise PIWEngineError(
                    f"Unsupported implementation basis for {label}: {implementation!r}"
                )
            if not isinstance(refs, list) or any(
                not isinstance(ref, str) or not ref.startswith("SRC-") for ref in refs
            ):
                raise PIWEngineError(f"Invalid public_source_refs for {label}: {refs!r}")

        expected_status_contract = {
            "mode": "declarative_output_only",
            "downstream_consumer": "not_implemented",
            "affects_risk_level_eligibility": False,
        }
        if self.rules.get("status_action_contract") != expected_status_contract:
            raise PIWEngineError(
                "status_action_contract must declare a non-consumed output that "
                "does not alter risk-level eligibility"
            )

        registry = self.rules.get("flag_registry")
        if not isinstance(registry, Mapping) or not registry:
            raise PIWEngineError("rules_config must define a non-empty flag_registry")
        registered_flags = {str(flag) for flag in registry}
        referenced_flags: set[str] = set()
        for rule in self.rules.get("rules", []):
            referenced_flags.update(self._condition_flag_references(rule["condition"]))
        for rule in self.rules.get("status_rules", []):
            referenced_flags.add(str(rule["applies_when_flag"]))
            referenced_flags.update(str(flag) for flag in rule["trigger_any_flags"])
        undeclared = sorted(referenced_flags - registered_flags)
        if undeclared:
            raise PIWEngineError(
                f"Rule configuration references undeclared flags: {undeclared}"
            )

    @classmethod
    def _condition_flag_references(cls, condition: Mapping[str, Any]) -> set[str]:
        references: set[str] = set()
        if "all" in condition:
            for part in condition["all"]:
                references.update(cls._condition_flag_references(part))
        if "flag" in condition:
            references.add(str(condition["flag"]))
        return references

    def score_questionnaire(
        self,
        responses: Mapping[str, str | Sequence[str]],
        *,
        require_complete: bool = True,
    ) -> tuple[float, dict[str, float]]:
        if require_complete:
            missing = sorted(set(self._questions) - set(responses))
            extra = sorted(set(responses) - set(self._questions))
            if missing:
                raise PIWEngineError(f"Missing questionnaire responses: {missing}")
            if extra:
                raise PIWEngineError(f"Unknown questionnaire responses: {extra}")

        question_scores: dict[str, float] = {}
        for question_id, response in responses.items():
            if question_id not in self._questions:
                raise PIWEngineError(f"Unknown question: {question_id}")
            question = self._questions[question_id]
            score_map = self._option_scores[question_id]
            question_type = question["type"]

            if question_type == "single":
                if not isinstance(response, str):
                    raise PIWEngineError(
                        f"{question_id} requires one option ID, not a sequence"
                    )
                if response not in score_map:
                    raise PIWEngineError(
                        f"Unknown option for {question_id}: {response}"
                    )
                question_scores[question_id] = score_map[response]
            elif question_type == "multi":
                if isinstance(response, str) or not isinstance(response, Sequence):
                    raise PIWEngineError(
                        f"{question_id} requires a non-string sequence of option IDs"
                    )
                selected = list(dict.fromkeys(response))
                if not selected:
                    raise PIWEngineError(f"{question_id} requires at least one option")
                unknown = sorted(set(selected) - set(score_map))
                if unknown:
                    raise PIWEngineError(
                        f"Unknown options for {question_id}: {unknown}"
                    )
                question_scores[question_id] = max(score_map[item] for item in selected)
            else:
                raise PIWEngineError(
                    f"Unsupported question type for {question_id}: {question_type}"
                )

        raw_score = float(sum(question_scores.values()))
        lower, upper = self.questionnaire.get("score_range", [0, 126])
        if raw_score < float(lower) or raw_score > float(upper):
            raise PIWEngineError(
                f"Raw score {raw_score} falls outside configured range [{lower}, {upper}]"
            )
        return raw_score, question_scores

    def classify_raw_score(self, raw_score: float) -> int:
        lower, upper = self.questionnaire.get("score_range", [0, 126])
        if raw_score < float(lower) or raw_score > float(upper):
            raise PIWEngineError(
                f"raw_score must fall within [{lower}, {upper}], got {raw_score}"
            )
        for band in self.questionnaire["piw_bands"]:
            low = float(band["lower_inclusive"])
            if "upper_exclusive" in band:
                if low <= raw_score < float(band["upper_exclusive"]):
                    return int(band["level"])
            else:
                if low <= raw_score <= float(band["upper_inclusive"]):
                    return int(band["level"])
        raise PIWEngineError(f"No PIW band matched raw score: {raw_score}")

    def evaluate(
        self,
        responses: Mapping[str, str | Sequence[str]],
        *,
        flags: Mapping[str, bool] | None = None,
    ) -> DecisionResult:
        supplied_flags = dict(flags or {})
        unknown_flags = sorted(set(supplied_flags) - self._registered_flags)
        if unknown_flags:
            raise PIWEngineError(f"Unknown runtime flags: {unknown_flags}")

        raw_score, question_scores = self.score_questionnaire(responses)
        initial_piw = self.classify_raw_score(raw_score)

        triggered: list[TriggeredRule] = []
        for rule in self.rules.get("rules", []):
            if self._condition_is_true(
                rule["condition"], responses, question_scores, supplied_flags
            ):
                outcome = self._rule_outcome(initial_piw, rule["outcome"])
                triggered.append(
                    TriggeredRule(
                        rule_id=str(rule["id"]),
                        outcome_piw=outcome,
                        provenance=str(rule.get("provenance", "portfolio_design")),
                        normative_basis=str(rule["basis"]["normative"]),
                        implementation_basis=str(rule["basis"]["implementation"]),
                        public_source_refs=tuple(str(item) for item in rule["basis"]["public_source_refs"]),
                    )
                )

        final_piw = min([initial_piw, *[rule.outcome_piw for rule in triggered]])
        status_actions = self._evaluate_status_rules(supplied_flags)
        return DecisionResult(
            raw_score=raw_score,
            initial_piw=initial_piw,
            final_piw=final_piw,
            question_scores=question_scores,
            triggered_rules=tuple(triggered),
            status_actions=tuple(status_actions),
        )

    def _condition_is_true(
        self,
        condition: Mapping[str, Any],
        responses: Mapping[str, str | Sequence[str]],
        question_scores: Mapping[str, float],
        flags: Mapping[str, bool],
    ) -> bool:
        if "all" in condition:
            return all(
                self._condition_is_true(part, responses, question_scores, flags)
                for part in condition["all"]
            )
        if "question" in condition:
            question_id = condition["question"]
            selected = responses.get(question_id)
            allowed = set(condition.get("includes", []))
            if isinstance(selected, str):
                return selected in allowed
            if isinstance(selected, Sequence):
                return bool(set(selected) & allowed)
            return False
        if "flag" in condition:
            return bool(flags.get(str(condition["flag"]), False)) is bool(
                condition.get("equals", True)
            )
        if "question_score_lte" in condition:
            spec = condition["question_score_lte"]
            return question_scores[spec["question"]] <= float(spec["value"])
        if "question_score_gte" in condition:
            spec = condition["question_score_gte"]
            return question_scores[spec["question"]] >= float(spec["value"])
        raise PIWEngineError(f"Unsupported rule condition: {condition}")

    def _rule_outcome(self, initial_piw: int, outcome: Any) -> int:
        if outcome == "special_cap_4":
            mapping = self.rules["special_cap_4_mapping"]
            if initial_piw in mapping:
                return int(mapping[initial_piw])
            return int(mapping[str(initial_piw)])
        if isinstance(outcome, Mapping) and "cap" in outcome:
            return min(initial_piw, int(outcome["cap"]))
        raise PIWEngineError(f"Unsupported rule outcome: {outcome}")

    def _evaluate_status_rules(self, flags: Mapping[str, bool]) -> list[str]:
        actions: list[str] = []
        for rule in self.rules.get("status_rules", []):
            if not flags.get(str(rule["applies_when_flag"]), False):
                continue
            if any(flags.get(str(flag), False) for flag in rule["trigger_any_flags"]):
                actions.append(str(rule["result"]))
        return actions


def copy_mapping(source: Mapping[str, Any]) -> dict[str, Any]:
    """Deep-copy a mapping through standard Python containers."""
    return copy.deepcopy(dict(source))
