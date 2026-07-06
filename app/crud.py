import sqlite3
from typing import Dict, Any, List
from app.database import get_db
from app.models import GeminiFoodParseResult

def create_food_log(raw_text: str, parse_result: GeminiFoodParseResult) -> Dict[str, Any]:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO logs (raw_text) VALUES (?);", (raw_text,))
        log_id = cursor.lastrowid
        
        inserted_items = []
        for item in parse_result.items:
            cursor.execute("""
            INSERT INTO parsed_items (
                log_id, food_name, category, sub_category, 
                is_polyphenol_rich, polyphenol_score, is_upf, upf_reasons,
                is_protein, protein_type
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                log_id,
                item.food_name,
                item.category,
                item.sub_category or "",
                1 if item.is_polyphenol_rich else 0,
                item.polyphenol_score,
                1 if item.is_upf else 0,
                item.upf_reasons or "",
                1 if item.is_protein else 0,
                item.protein_type or ""
            ))
            item_id = cursor.lastrowid
            inserted_items.append({
                "id": item_id,
                "food_name": item.food_name,
                "category": item.category,
                "sub_category": item.sub_category,
                "is_polyphenol_rich": item.is_polyphenol_rich,
                "polyphenol_score": item.polyphenol_score,
                "is_upf": item.is_upf,
                "upf_reasons": item.upf_reasons,
                "is_protein": item.is_protein,
                "protein_type": item.protein_type
            })
            
        cursor.execute("SELECT id, timestamp, raw_text FROM logs WHERE id = ?;", (log_id,))
        log_data = cursor.fetchone()
        log_data["items"] = inserted_items
        log_data["summary_notes"] = parse_result.summary_notes
        return log_data

def delete_food_log(log_id: int) -> bool:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM logs WHERE id = ?;", (log_id,))
        return cursor.rowcount > 0

def get_recent_logs(limit: int = 20) -> List[Dict[str, Any]]:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
        SELECT id, timestamp, raw_text 
        FROM logs 
        ORDER BY timestamp DESC 
        LIMIT ?;
        """, (limit,))
        logs = cursor.fetchall()
        
        for log in logs:
            cursor.execute("""
            SELECT id, food_name, category, sub_category, is_polyphenol_rich, polyphenol_score, is_upf, upf_reasons, is_protein, protein_type
            FROM parsed_items
            WHERE log_id = ?;
            """, (log["id"],))
            log["items"] = cursor.fetchall()
            
        return logs

def get_microbiome_stats() -> Dict[str, Any]:
    with get_db() as conn:
        cursor = conn.cursor()
        
        # 1. Rolling 7-day plant count (unique plant names)
        cursor.execute("""
        SELECT COUNT(DISTINCT LOWER(food_name)) as count, GROUP_CONCAT(DISTINCT food_name) as unique_plants
        FROM parsed_items
        WHERE category = 'plant' 
          AND created_at >= datetime('now', '-7 days', 'localtime');
        """)
        plant_res = cursor.fetchone()
        rolling_plants_count = plant_res["count"] if plant_res and plant_res["count"] else 0
        unique_plants_list = plant_res["unique_plants"].split(",") if plant_res and plant_res["unique_plants"] else []

        # 2. Today's probiotic count (unique probiotic food items)
        cursor.execute("""
        SELECT COUNT(DISTINCT LOWER(food_name)) as count, GROUP_CONCAT(DISTINCT food_name) as unique_probiotics
        FROM parsed_items
        WHERE category = 'probiotic' 
          AND date(created_at) = date('now', 'localtime');
        """)
        prob_res = cursor.fetchone()
        today_probiotics_count = prob_res["count"] if prob_res and prob_res["count"] else 0
        today_probiotics_list = prob_res["unique_probiotics"].split(",") if prob_res and prob_res["unique_probiotics"] else []

        # 3. Today's Protein Diversity count (unique protein sources logged today)
        cursor.execute("""
        SELECT COUNT(DISTINCT LOWER(food_name)) as count, GROUP_CONCAT(DISTINCT food_name) as unique_proteins
        FROM parsed_items
        WHERE is_protein = 1
          AND date(created_at) = date('now', 'localtime');
        """)
        prot_res = cursor.fetchone()
        today_proteins_count = prot_res["count"] if prot_res and prot_res["count"] else 0
        today_proteins_list = prot_res["unique_proteins"].split(",") if prot_res and prot_res["unique_proteins"] else []

        # 4. Today's UPF alerts count
        cursor.execute("""
        SELECT COUNT(*) as count
        FROM parsed_items
        WHERE is_upf = 1
          AND date(created_at) = date('now', 'localtime');
        """)
        upf_res = cursor.fetchone()
        today_upf_count = upf_res["count"] if upf_res and upf_res["count"] else 0

        # 5. Today's Fasting Window
        cursor.execute("""
        SELECT fasting_hours, is_achieved
        FROM fasting_logs
        WHERE date = date('now', 'localtime');
        """)
        fasting_res = cursor.fetchone()
        today_fasting = fasting_res if fasting_res else {"fasting_hours": 0.0, "is_achieved": False}

        # 6. Weekly Polyphenols (last 7 days)
        cursor.execute("""
        SELECT COUNT(DISTINCT LOWER(food_name)) as count, SUM(polyphenol_score) as total_score, GROUP_CONCAT(DISTINCT food_name) as items
        FROM parsed_items
        WHERE is_polyphenol_rich = 1
          AND created_at >= datetime('now', '-7 days', 'localtime');
        """)
        poly_res = cursor.fetchone()
        weekly_poly_count = poly_res["count"] if poly_res and poly_res["count"] else 0
        weekly_poly_score = poly_res["total_score"] if poly_res and poly_res["total_score"] else 0
        weekly_poly_items = poly_res["items"].split(",") if poly_res and poly_res["items"] else []
        weekly_poly_items = sorted(list(set([x.strip() for x in weekly_poly_items if x.strip()])))

        # 7. Weekly Vegetables (Sunday to Sunday)
        # SQLite's Sunday of current week local time:
        # date('now', 'localtime', '-' || strftime('%w', 'now', 'localtime') || ' days')
        cursor.execute("""
        SELECT COUNT(DISTINCT LOWER(food_name)) as count, GROUP_CONCAT(DISTINCT food_name) as items
        FROM parsed_items
        WHERE (category = 'plant' AND (sub_category = 'vegetable' OR sub_category LIKE '%vegetable%'))
          AND date(created_at) >= date('now', 'localtime', '-' || strftime('%w', 'now', 'localtime') || ' days')
          AND date(created_at) < date('now', 'localtime', '-' || strftime('%w', 'now', 'localtime') || ' days', '+7 days');
        """)
        veg_res = cursor.fetchone()
        weekly_veg_count = veg_res["count"] if veg_res and veg_res["count"] else 0
        weekly_veg_items = veg_res["items"].split(",") if veg_res and veg_res["items"] else []
        weekly_veg_items = sorted(list(set([x.strip() for x in weekly_veg_items if x.strip()])))

        return {
            "rolling_plants": {
                "count": rolling_plants_count,
                "goal": 30,
                "percentage": min(100, round((rolling_plants_count / 30.0) * 100, 1)),
                "items": unique_plants_list
            },
            "today_probiotics": {
                "count": today_probiotics_count,
                "goal": 3,
                "percentage": min(100, round((today_probiotics_count / 3.0) * 100, 1)),
                "items": today_probiotics_list
            },
            "today_proteins": {
                "count": today_proteins_count,
                "items": today_proteins_list
            },
            "today_upf_count": today_upf_count,
            "today_fasting": today_fasting,
            "weekly_polyphenols": {
                "count": weekly_poly_count,
                "total_score": weekly_poly_score,
                "items": weekly_poly_items
            },
            "weekly_vegetables": {
                "count": weekly_veg_count,
                "items": weekly_veg_items
            }
        }

def log_fasting(date_str: str, hours: float) -> Dict[str, Any]:
    with get_db() as conn:
        cursor = conn.cursor()
        is_achieved = 1 if hours >= 12.0 else 0
        cursor.execute("""
        INSERT INTO fasting_logs (date, fasting_hours, is_achieved)
        VALUES (?, ?, ?)
        ON CONFLICT(date) DO UPDATE SET
            fasting_hours = excluded.fasting_hours,
            is_achieved = excluded.is_achieved;
        """, (date_str, hours, is_achieved))
        
        return {"date": date_str, "fasting_hours": hours, "is_achieved": bool(is_achieved)}
