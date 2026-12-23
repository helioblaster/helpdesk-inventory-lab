"""Offline, synthetic IT asset inventory and help desk triage."""
from __future__ import annotations
import argparse
import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class Asset:
    asset_id: str
    device_type: str
    hostname: str
    operating_system: str
    status: str


@dataclass(frozen=True)
class Issue:
    issue_id: str
    asset_id: str
    category: str
    scope: str
    description: str


VALID_ASSET_STATUS = {"active", "retired", "maintenance"}
VALID_CATEGORIES = {"network", "windows", "hardware", "access", "security"}
VALID_SCOPE = {"single", "multiple", "unknown"}


def rows(path: Path, fields: Iterable[str]):
    with path.open(encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != list(fields):
            raise ValueError(f"Invalid CSV header in {path.name}")
        for number, row in enumerate(reader, 2):
            if None in row or any(value is None or not value.strip() for value in row.values()):
                raise ValueError(f"Invalid row {number} in {path.name}")
            yield number, {k: v.strip() for k, v in row.items()}


def load_assets(path: Path) -> dict[str, Asset]:
    inventory = {}
    hosts = set()
    for number, row in rows(path, Asset.__dataclass_fields__):
        asset_id = row["asset_id"].upper()
        hostname = row["hostname"].casefold()
        status = row["status"].lower()
        if asset_id in inventory:
            raise ValueError(f"Duplicate asset ID at row {number}: {asset_id}")
        if hostname in hosts:
            raise ValueError(f"Duplicate hostname at row {number}: {hostname}")
        if status not in VALID_ASSET_STATUS:
            raise ValueError(f"Invalid asset status at row {number}: {status}")
        inventory[asset_id] = Asset(asset_id, row["device_type"], hostname, row["operating_system"], status)
        hosts.add(hostname)
    return inventory


def load_issues(path: Path) -> list[Issue]:
    issues = []
    identifiers = set()
    for number, row in rows(path, Issue.__dataclass_fields__):
        issue_id = row["issue_id"].upper()
        category, scope = row["category"].lower(), row["scope"].lower()
        if issue_id in identifiers:
            raise ValueError(f"Duplicate issue ID at row {number}: {issue_id}")
        if category not in VALID_CATEGORIES or scope not in VALID_SCOPE:
            raise ValueError(f"Invalid category/scope at row {number}")
        identifiers.add(issue_id)
        issues.append(Issue(issue_id, row["asset_id"].upper(), category, scope, row["description"]))
    return issues


def triage(issue: Issue, inventory: dict[str, Asset]) -> dict:
    """Produce transparent recommendation, not changes to real devices."""
    asset = inventory.get(issue.asset_id)
    if issue.category == "security":
        priority, queue, action = "P1", "Security", "Preserve evidence; notify security; do not modify the device."
    elif issue.scope == "multiple":
        priority, queue, action = "P2", "Infrastructure N2", "Record affected devices and time; escalate shared service outage."
    elif asset is None:
        priority, queue, action = "P3", "Asset Management", "Verify asset identifier before troubleshooting."
    elif asset.status != "active":
        priority, queue, action = "P3", "Asset Management", "Verify lifecycle status and owner before troubleshooting."
    elif issue.scope == "unknown":
        priority, queue, action = "P3", "Help Desk N1", "Confirm scope and record symptoms before changing configuration."
    else:
        priority, queue = "P3", "Help Desk N1"
        action = {
            "network": "Check physical/Wi-Fi connection; record IP, DNS and gateway observations.",
            "windows": "Record OS/version/error; check restart status and recent changes.",
            "hardware": "Record model and symptoms; verify power and cable connections.",
            "access": "Verify requestor identity via approved process; never collect passwords."
        }[issue.category]
    return {"issue_id": issue.issue_id, "asset_id": issue.asset_id,
            "category": issue.category, "scope": issue.scope,
            "asset_status": asset.status if asset else "unknown",
            "priority": priority, "queue": queue, "next_action": action,
            "description": issue.description}


def make_report(assets_path: Path, issues_path: Path) -> dict:
    assets, issues = load_assets(assets_path), load_issues(issues_path)
    results = [triage(issue, assets) for issue in issues]
    by_priority = {p: sum(item["priority"] == p for item in results) for p in ("P1", "P2", "P3")}
    return {"inventory_count": len(assets), "ticket_count": len(results),
            "priority_counts": by_priority, "recommendations": results}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, default=Path("data/assets.csv"))
    parser.add_argument("--issues", type=Path, default=Path("data/issues.csv"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        report = make_report(args.assets, args.issues)
    except (OSError, ValueError) as error:
        parser.exit(2, f"Inventory validation failed: {error}\n")
    payload = json.dumps(report, indent=2, ensure_ascii=False)
    if args.output:
        args.output.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)


if __name__ == "__main__":
    main()
