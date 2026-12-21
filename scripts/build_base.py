import json
from datetime import datetime, timezone
from pathlib import Path

WEIGHTS_BY_POS = {
    "GOL": {"saves_pct": 0.65, "xg_prevented": 0.35},
    "ZAG": {"aerial_win_pct": 0.40, "clearances_p90": 0.35, "pass_acc": 0.25},
    "LAT": {"def_duels_win_pct": 0.35, "prog_passes_p90": 0.35, "cross_acc_p90": 0.30},
    "VOL": {"tackles_p90": 0.35, "interceptions_p90": 0.35, "pass_acc": 0.30},
    "MEI": {"key_passes_p90": 0.40, "xa_p90": 0.35, "dribbles_p90": 0.25},
    "ATA": {"xg_p90": 0.50, "shots_p90": 0.25, "goal_contrib_p90": 0.25},
}

def percentile_rank(values, value):
    if len(values) <= 1:
        return 75
    below = sum(1 for v in values if v < value)
    equal = sum(1 for v in values if v == value)
    return round(((below + 0.5 * (equal - 1)) / (len(values) - 1)) * 100)

def build_base(input_path="data/raw_players.json", output_path="data/base_2027_latest.json"):
    raw = json.loads(Path(input_path).read_text(encoding="utf-8"))
    players = raw.get("players", [])

    by_pos = {}
    for p in players:
        pos = p.get("primaryPos") or p.get("pos") or "VOL"
        by_pos.setdefault(pos, {})
        for metric, val in p.get("stats", {}).items():
            by_pos[pos].setdefault(metric, []).append(val)

    processed = []
    for p in players:
        pos = p.get("primaryPos") or p.get("pos") or "VOL"
        weights = WEIGHTS_BY_POS.get(pos, {})
        stats = p.get("stats", {})

        weighted_sum = 0.0
        total_weight = 0.0
        for metric, w in weights.items():
            if metric in stats:
                pct = percentile_rank(by_pos[pos][metric], stats[metric])
                weighted_sum += pct * w
                total_weight += w

        score = round(55 + (weighted_sum / total_weight) * 0.44) if total_weight else 75
        contract = p.get("contract", {})
        months_rem = contract.get("monthsRemaining", 12)

        processed.append({
            "id": p.get("id"),
            "name": p["name"],
            "club": p["club"],
            "nationality": p.get("nationality", "BRA"),
            "isForeign": bool(p.get("isForeign", False)),
            "age": p.get("age", 26),
            "primaryPos": pos,
            "secondaryPos": p.get("secondaryPos", []),
            "pos": pos,
            "score": min(99, max(50, score)),
            "dist": f'{p.get("avg_km", 10.5):.1f} km',
            "market_value": p.get("market_value", "R$ 10M"),
            "contract": {
                "monthlySalary": contract.get("monthlySalary", 300000),
                "monthsRemaining": months_rem,
                "preContractEligible": bool(contract.get("preContractEligible", months_rem <= 6)),
            },
        })

    output = {
        "season": raw.get("season", 2027),
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "foreignRules": raw.get("foreignRules", {
            "cbf_serie_a_max_matchday": 9,
            "conmebol_max_squad": 50,
        }),
        "clubs": raw.get("clubs", []),
        "players": processed,
    }

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Gerado {output_path} com {len(processed)} atletas.")

if __name__ == "__main__":
    build_base()
