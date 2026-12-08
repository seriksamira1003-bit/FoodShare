"""Аналитика тек база деректерінен және орындалған тапсырыстардан есептеледі."""
from __future__ import annotations

from datetime import date, timedelta

from .common import FoodShareError


class AnalyticsMixin:
    def analytics(self, actor_id, days=30, include_samples=False):
        user = self._active_user(actor_id)
        if user["role"] not in {"customer", "restaurant", "superadmin"}:
            raise FoodShareError("Permission denied.")
        if isinstance(days, bool) or not isinstance(days, int) or not 1 <= days <= 366:
            raise FoodShareError("Choose an analytics period from 1 to 366 days.")
        today = date.today()
        first_day = today - timedelta(days=days-1)
        first = first_day.isoformat() + "T00:00:00"
        final = (today + timedelta(days=1)).isoformat() + "T00:00:00"
        where = "1=1"
        params = []
        if user["role"] == "customer":
            where += " AND r.customer_id=?"
            params.append(actor_id)
        elif user["role"] == "restaurant":
            where += " AND l.owner_id=?"
            params.append(actor_id)
        if not include_samples:
            where += " AND l.is_sample=0"
        rows = [dict(r) for r in self.connection.execute(
            "SELECT r.*,l.category,l.is_sample FROM reservations r JOIN listings l ON l.id=r.listing_id "
            "WHERE " + where, params)]
        totals = dict(completed_orders=0, cancelled_orders=0, active_orders=0, saved_servings=0,
                      savings=0, total_paid=0, offer_count=0, estimated_orders=0)
        daily = {(first_day+timedelta(days=index)).isoformat(): {
            "date": (first_day+timedelta(days=index)).isoformat(), "servings": 0, "orders": 0, "savings": 0
        } for index in range(days)}
        categories = {}
        for row in rows:
            event_time = row["completed_at"] if row["status"] == "completed" else row["created_at"]
            if not first <= event_time < final:
                continue
            if row["status"] == "cancelled":
                totals["cancelled_orders"] += 1
            elif row["status"] == "reserved":
                totals["active_orders"] += 1
            elif row["status"] == "completed":
                saved = row["quantity"]
                difference = max(0, row["unit_original_price"] - row["unit_price"]) * saved
                totals["completed_orders"] += 1
                totals["saved_servings"] += saved
                totals["total_paid"] += row["unit_price"] * saved
                totals["savings"] += difference
                totals["estimated_orders"] += int(bool(row["price_snapshot_estimated"]))
                day = daily.get(event_time[:10])
                if day:
                    day["servings"] += saved
                    day["orders"] += 1
                    day["savings"] += difference
                categories[row["category"]] = categories.get(row["category"], 0) + saved
        offer_where = "l.status!='removed'"
        offer_params = []
        if user["role"] == "restaurant":
            offer_where += " AND l.owner_id=?"
            offer_params.append(actor_id)
        elif user["role"] == "customer":
            offer_where += " AND EXISTS (SELECT 1 FROM reservations r WHERE r.listing_id=l.id AND r.customer_id=?)"
            offer_params.append(actor_id)
        if not include_samples:
            offer_where += " AND l.is_sample=0"
        totals["offer_count"] = self.connection.execute(
            "SELECT COUNT(*) FROM listings l WHERE " + offer_where, offer_params).fetchone()[0]
        return {"totals": totals, "daily": list(daily.values()),
                "categories": [{"category": key, "servings": count} for key, count in sorted(categories.items())]}

    def stats(self, owner_id):
        """Legacy compact counters retained for old screen/test compatibility."""
        self._restaurant(owner_id)
        row = self.connection.execute("""SELECT COUNT(*) total,
            COALESCE(SUM(CASE WHEN status='active' THEN 1 ELSE 0 END),0) active,
            COALESCE(SUM(CASE WHEN price=0 THEN 1 ELSE 0 END),0) free
            FROM listings WHERE owner_id=? AND status!='removed'""", (owner_id,)).fetchone()
        extra = self.connection.execute("""SELECT COUNT(*) reservations,
            COALESCE(SUM(CASE WHEN r.status='completed' THEN r.quantity ELSE 0 END),0) saved_servings
            FROM reservations r JOIN listings l ON l.id=r.listing_id WHERE l.owner_id=?""", (owner_id,)).fetchone()
        return {**dict(row), **dict(extra)}
