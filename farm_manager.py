#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, os, sys
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Any, Dict, List, Optional

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
DEFAULT_DB_PATH = os.path.join(DATA_DIR, "records.json")

def ensure_data_dir() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)

def load_db(db_path: str) -> List[Dict[str, Any]]:
    ensure_data_dir()
    if not os.path.exists(db_path):
        return []
    with open(db_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("Database file must contain a JSON array.")
    return data

def save_db(db_path: str, records: List[Dict[str, Any]]) -> None:
    ensure_data_dir()
    with open(db_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)

def parse_date(date_str: str) -> str:
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Date must be in YYYY-MM-DD format.")
    return date_str

def positive_float(x: str, field_name: str) -> float:
    try:
        v = float(x)
    except ValueError:
        raise ValueError(f"{field_name} must be a number.")
    if v < 0:
        raise ValueError(f"{field_name} must be >= 0.")
    return v

def next_id(records: List[Dict[str, Any]]) -> int:
    used = [r.get("id", 0) for r in records if isinstance(r.get("id", None), int)]
    return (max(used) + 1) if used else 1

@dataclass
class FarmRecord:
    id: int
    crop: str
    planting_date: str
    area_ha: float
    input_cost: float
    yield_kg: float
    price_per_kg: float
    notes: str = ""

    @property
    def revenue(self) -> float:
        return self.yield_kg * self.price_per_kg

    @property
    def profit(self) -> float:
        return self.revenue - self.input_cost

def record_from_dict(d: Dict[str, Any]) -> FarmRecord:
    return FarmRecord(
        id=int(d["id"]),
        crop=str(d["crop"]),
        planting_date=str(d["planting_date"]),
        area_ha=float(d["area_ha"]),
        input_cost=float(d["input_cost"]),
        yield_kg=float(d["yield_kg"]),
        price_per_kg=float(d["price_per_kg"]),
        notes=str(d.get("notes", "")),
    )

def format_money(x: float) -> str:
    return f"{x:,.2f}"

def cmd_add(args: argparse.Namespace) -> None:
    records = load_db(args.db)
    rid = next_id(records)
    crop = args.crop.strip()
    if not crop:
        raise ValueError("Crop name cannot be empty.")
    rec = FarmRecord(
        id=rid,
        crop=crop,
        planting_date=parse_date(args.planting_date),
        area_ha=positive_float(args.area_ha, "area_ha"),
        input_cost=positive_float(args.input_cost, "input_cost"),
        yield_kg=positive_float(args.yield_kg, "yield_kg"),
        price_per_kg=positive_float(args.price_per_kg, "price_per_kg"),
        notes=(args.notes or "").strip(),
    )
    records.append(asdict(rec))
    save_db(args.db, records)
    print(f"✅ Added record #{rid} ({crop})")

def cmd_list(args: argparse.Namespace) -> None:
    records = load_db(args.db)
    if not records:
        print("No records found.")
        return
    if args.crop:
        records = [r for r in records if str(r.get("crop","")).lower() == args.crop.lower()]
    records = sorted(records, key=lambda r: str(r.get("planting_date","")), reverse=True)
    print("-"*88)
    print(f"{'ID':<4} {'Crop':<16} {'Date':<12} {'Area(ha)':>9} {'Yield(kg)':>10} {'Profit':>14}")
    print("-"*88)
    for r in records:
        fr = record_from_dict(r)
        print(f"{fr.id:<4} {fr.crop:<16} {fr.planting_date:<12} {fr.area_ha:>9.2f} {fr.yield_kg:>10.2f} {format_money(fr.profit):>14}")
    print("-"*88)
    print(f"Total records: {len(records)}")

def find_record_index(records: List[Dict[str, Any]], rid: int) -> int:
    for i, r in enumerate(records):
        if int(r.get("id", -1)) == rid:
            return i
    return -1

def cmd_view(args: argparse.Namespace) -> None:
    records = load_db(args.db)
    idx = find_record_index(records, args.id)
    if idx == -1:
        print(f"Record with id={args.id} not found.")
        return
    fr = record_from_dict(records[idx])
    print(json.dumps(asdict(fr), indent=2, ensure_ascii=False))
    print(f"\nRevenue: {format_money(fr.revenue)} | Profit: {format_money(fr.profit)}")

def cmd_update(args: argparse.Namespace) -> None:
    records = load_db(args.db)
    idx = find_record_index(records, args.id)
    if idx == -1:
        print(f"Record with id={args.id} not found.")
        return
    current = record_from_dict(records[idx])
    if args.crop is not None:
        c = args.crop.strip()
        if not c:
            raise ValueError("Crop name cannot be empty.")
        current.crop = c
    if args.planting_date is not None:
        current.planting_date = parse_date(args.planting_date)
    if args.area_ha is not None:
        current.area_ha = positive_float(args.area_ha, "area_ha")
    if args.input_cost is not None:
        current.input_cost = positive_float(args.input_cost, "input_cost")
    if args.yield_kg is not None:
        current.yield_kg = positive_float(args.yield_kg, "yield_kg")
    if args.price_per_kg is not None:
        current.price_per_kg = positive_float(args.price_per_kg, "price_per_kg")
    if args.notes is not None:
        current.notes = args.notes.strip()
    records[idx] = asdict(current)
    save_db(args.db, records)
    print(f"✅ Updated record #{args.id}")

def cmd_delete(args: argparse.Namespace) -> None:
    records = load_db(args.db)
    idx = find_record_index(records, args.id)
    if idx == -1:
        print(f"Record with id={args.id} not found.")
        return
    deleted = record_from_dict(records[idx])
    records.pop(idx)
    save_db(args.db, records)
    print(f"🗑️ Deleted record #{deleted.id} ({deleted.crop})")

def cmd_report(args: argparse.Namespace) -> None:
    records = load_db(args.db)
    if not records:
        print("No records found.")
        return
    farm_records = [record_from_dict(r) for r in records]
    total_area = sum(r.area_ha for r in farm_records)
    total_yield = sum(r.yield_kg for r in farm_records)
    total_input = sum(r.input_cost for r in farm_records)
    total_revenue = sum(r.revenue for r in farm_records)
    total_profit = total_revenue - total_input
    print("\n=== FARM SUMMARY REPORT ===")
    print(f"Total records : {len(farm_records)}")
    print(f"Total area(ha): {total_area:.2f}")
    print(f"Total yield(kg): {total_yield:.2f}")
    print(f"Total input cost: {format_money(total_input)}")
    print(f"Total revenue   : {format_money(total_revenue)}")
    print(f"Total profit    : {format_money(total_profit)}")

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="farm_manager", description="Farm Data Management System (CRUD + reporting).")
    p.add_argument("--db", default=DEFAULT_DB_PATH, help="Path to JSON database file")
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("add")
    a.add_argument("--crop", required=True)
    a.add_argument("--planting-date", required=True)
    a.add_argument("--area-ha", required=True)
    a.add_argument("--input-cost", required=True)
    a.add_argument("--yield-kg", required=True)
    a.add_argument("--price-per-kg", required=True)
    a.add_argument("--notes", default="")
    a.set_defaults(func=cmd_add)

    l = sub.add_parser("list")
    l.add_argument("--crop")
    l.set_defaults(func=cmd_list)

    v = sub.add_parser("view")
    v.add_argument("id", type=int)
    v.set_defaults(func=cmd_view)

    u = sub.add_parser("update")
    u.add_argument("id", type=int)
    u.add_argument("--crop")
    u.add_argument("--planting-date")
    u.add_argument("--area-ha")
    u.add_argument("--input-cost")
    u.add_argument("--yield-kg")
    u.add_argument("--price-per-kg")
    u.add_argument("--notes")
    u.set_defaults(func=cmd_update)

    d = sub.add_parser("delete")
    d.add_argument("id", type=int)
    d.set_defaults(func=cmd_delete)

    r = sub.add_parser("report")
    r.set_defaults(func=cmd_report)

    return p

def main(argv: Optional[List[str]] = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    args = build_parser().parse_args(argv)
    try:
        args.func(args)
        return 0
    except ValueError as e:
        print(f"❌ Error: {e}")
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
