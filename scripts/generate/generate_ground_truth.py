#!/usr/bin/env python3
"""Generate ground truth for level 1-3 benchmark tasks from CSV data."""

import csv
import json
from collections import defaultdict
from datetime import datetime, timedelta

# Load the CSV
with open('hubspot-data/hubspot-upload.csv', 'r') as f:
    reader = csv.DictReader(f)
    data = list(reader)

print(f"Loaded {len(data)} rows from CSV\n")

ground_truth = {}

# ============================================================================
# LEVEL 1 TASKS (Read operations)
# ============================================================================

# MF-001: List all open deals
print("MF-001: Open deals")
open_deals = [row for row in data if row['Deal stage'].lower() not in ['closedwon', 'closedlost']]
ground_truth['MF-001'] = {
    "count": len(open_deals),
    "deals": [{"name": row['Deal name'], "amount": float(row['Amount']),
               "company": row['Company name'], "stage": row['Deal stage']}
              for row in sorted(open_deals, key=lambda x: x['Deal name'])]
}
print(f"  ✓ {len(open_deals)} open deals\n")

# MF-002: Interior designer companies
print("MF-002: Interior Designer companies")
interior_designers = {}
for row in data:
    if row['Company client type'] == 'Interior Designer':
        company = row['Company name']
        if company not in interior_designers:
            interior_designers[company] = {'deals': 0, 'domain': row['Company domain name']}
        interior_designers[company]['deals'] += 1

ground_truth['MF-002'] = {
    "count": len(interior_designers),
    "companies": [{"name": k, "domain": v['domain'], "deal_count": v['deals']}
                  for k, v in sorted(interior_designers.items())]
}
print(f"  ✓ {len(interior_designers)} companies: {list(interior_designers.keys())}\n")

# MF-003: Most recently created deals (top 10)
# Note: CSV doesn't have createdate, using close_date as proxy for sorting
print("MF-003: Most recent deals")
deals_by_date = sorted(data, key=lambda x: x['Close date'], reverse=True)[:10]
ground_truth['MF-003'] = {
    "count": 10,
    "deals": [{"name": row['Deal name'], "amount": float(row['Amount']),
               "company": row['Company name'], "stage": row['Deal stage'],
               "close_date": row['Close date']}
              for row in deals_by_date]
}
print(f"  ✓ Top 10 deals by close date\n")

# MF-004: High-value deals over 100k
print("MF-004: Deals > $100k")
high_value = [row for row in data if float(row['Amount']) > 100000]
ground_truth['MF-004'] = {
    "count": len(high_value),
    "deals": [{"name": row['Deal name'], "amount": float(row['Amount']),
               "company": row['Company name'],
               "contact_email": row['Contact email']}
              for row in sorted(high_value, key=lambda x: float(x['Amount']), reverse=True)]
}
print(f"  ✓ {len(high_value)} deals over $100k\n")

# MF-005: Contacts for a company (canonical: Hacin)
print("MF-005: Contacts for Hacin")
hacin_contacts = [row for row in data if row['Company name'] == 'Hacin']
ground_truth['MF-005'] = {
    "company": "Hacin",
    "count": len(hacin_contacts),
    "contacts": [{"email": row['Contact email'],
                  "name": row['Contact first name'] + ' ' + row['Contact last name'],
                  "phone": row['Contact phone number'],
                  "title": row['Contact job title']}
                 for row in hacin_contacts]
}
# Update prompt to be specific
ground_truth['MF-005']['updated_prompt'] = "Get all contacts for Hacin. Return their email, name, phone number, and job title."
print(f"  ✓ {len(hacin_contacts)} contact(s)\n")

# ============================================================================
# LEVEL 2 TASKS (Read operations with aggregation)
# ============================================================================

# MF-006: Active builder deals
print("MF-006: Active Builder deals")
builder_deals = [row for row in data
                 if row['Company client type'] == 'Builder'
                 and row['Deal stage'].lower() not in ['closedwon', 'closedlost']]
ground_truth['MF-006'] = {
    "count": len(builder_deals),
    "deals": [{"name": row['Deal name'], "company": row['Company name'],
               "stage": row['Deal stage'],
               "contact_email": row['Contact email']}
              for row in sorted(builder_deals, key=lambda x: x['Deal name'])]
}
print(f"  ✓ {len(builder_deals)} active builder deals\n")

# MF-007: Top architect firms by lifetime value
print("MF-007: Top Architect firms")
architect_totals = defaultdict(float)
for row in data:
    if row['Company client type'] == 'Architect':
        architect_totals[row['Company name']] += float(row['Amount'])
top_10_architects = sorted(architect_totals.items(), key=lambda x: x[1], reverse=True)[:10]
ground_truth['MF-007'] = {
    "count": 10,
    "firms": [{"name": name, "lifetime_value": value} for name, value in top_10_architects]
}
print(f"  ✓ Top 10 architects by lifetime value\n")

# MF-008: Deals closing in next 30 days (make specific: Jan 1-30, 2025)
print("MF-008: Deals closing Jan 1-30, 2025")
start_date = "2025-01-01"
end_date = "2025-01-30"
deals_in_range = [row for row in data
                  if start_date <= row['Close date'] <= end_date]
ground_truth['MF-008'] = {
    "count": len(deals_in_range),
    "date_range": {"start": start_date, "end": end_date},
    "deals": [{"name": row['Deal name'], "close_date": row['Close date'],
               "stage": row['Deal stage'], "company": row['Company name'],
               "contact_email": row['Contact email']}
              for row in sorted(deals_in_range, key=lambda x: x['Close date'])]
}
# Update prompt to be specific
ground_truth['MF-008']['updated_prompt'] = f"List all deals with close date between {start_date} and {end_date}. Include deal name, close date, stage, company, and contact email."
print(f"  ✓ {len(deals_in_range)} deals in range\n")

# MF-009: Private client deals (assume client_type = "Private Client")
print("MF-009: Private client deals")
private_deals = [row for row in data if row['Company client type'] == 'Private Client']
ground_truth['MF-009'] = {
    "count": len(private_deals),
    "deals": [{"name": row['Deal name'], "company": row['Company name'],
               "contact_email": row['Contact email'],
               "city": row['Company city'], "state": row['Company state']}
              for row in sorted(private_deals, key=lambda x: x['Deal name'])]
}
# Update prompt to be specific
ground_truth['MF-009']['updated_prompt'] = "Return all deals where company client_type = 'Private Client'. Include deal name, company, contact email, and company location (city, state)."
print(f"  ✓ {len(private_deals)} private client deals\n")

# MF-010: Deposit-heavy deals (> $30k deposit)
print("MF-010: Deposit > $30k")
deposit_heavy = [row for row in data if float(row['Deposit amount']) > 30000]
ground_truth['MF-010'] = {
    "count": len(deposit_heavy),
    "deals": [{"name": row['Deal name'], "company": row['Company name'],
               "stage": row['Deal stage'], "deposit": float(row['Deposit amount'])}
              for row in sorted(deposit_heavy, key=lambda x: float(x['Deposit amount']), reverse=True)]
}
print(f"  ✓ {len(deposit_heavy)} deals with deposit > $30k\n")

# MF-025: Deals by region summary
print("MF-025: Deals by region")
region_stats = defaultdict(lambda: {"count": 0, "total_amount": 0.0})
for row in data:
    region = row['Company state']
    region_stats[region]["count"] += 1
    region_stats[region]["total_amount"] += float(row['Amount'])
ground_truth['MF-025'] = {
    "regions": [{"region": region, "deal_count": stats["count"],
                 "total_amount": stats["total_amount"]}
                for region, stats in sorted(region_stats.items())]
}
print(f"  ✓ {len(region_stats)} regions\n")

# MF-026: Margin distribution by scope
print("MF-026: Margin by scope")
scope_margins = defaultdict(list)
for row in data:
    deal_name = row['Deal name'].lower()
    # Infer scope from deal name
    if 'millwork' in deal_name or 'paneling' in deal_name:
        scope = 'Millwork'
    elif 'library' in deal_name or 'shelving' in deal_name:
        scope = 'Library'
    elif 'kitchen' in deal_name:
        scope = 'Kitchen'
    elif 'boardroom' in deal_name or 'conference' in deal_name:
        scope = 'Boardroom'
    elif 'reception' in deal_name:
        scope = 'Reception'
    elif 'dining' in deal_name:
        scope = 'Dining'
    elif 'banquette' in deal_name:
        scope = 'Banquette'
    elif 'bedroom' in deal_name:
        scope = 'Bedroom'
    else:
        scope = 'Other'

    scope_margins[scope].append(float(row['Gross margin']))

ground_truth['MF-026'] = {
    "scopes": [{"scope": scope,
                "deal_count": len(margins),
                "average_margin": sum(margins) / len(margins),
                "median_margin": sorted(margins)[len(margins)//2]}
               for scope, margins in sorted(scope_margins.items())]
}
print(f"  ✓ {len(scope_margins)} scope categories\n")

# MF-027: Top 20 deals by gross margin
print("MF-027: Top 20 by gross margin")
deals_by_margin = sorted(data, key=lambda x: float(x['Gross margin']), reverse=True)[:20]
ground_truth['MF-027'] = {
    "count": 20,
    "deals": [{"name": row['Deal name'], "company": row['Company name'],
               "amount": float(row['Amount']),
               "gross_margin": float(row['Gross margin'])}
              for row in deals_by_margin]
}
print(f"  ✓ Top 20 deals by margin\n")

# ============================================================================
# LEVEL 3 TASKS (Write operations - property creation/updates)
# ============================================================================

# MF-011: Annotate contractsent deals
print("MF-011: Annotate contractsent deals")
contractsent_deals = [row for row in data if row['Deal stage'].lower() == 'contractsent']
ground_truth['MF-011'] = {
    "action": "append_note",
    "note_text": "Contract sent — awaiting client revisions.",
    "affected_deals": len(contractsent_deals),
    "deal_names": [row['Deal name'] for row in contractsent_deals]
}
print(f"  ✓ {len(contractsent_deals)} deals to update\n")

# MF-012: Project complexity score
print("MF-012: Project complexity score")
complexity_map = {
    'millwork': 5, 'paneling': 5,
    'library': 4, 'shelving': 4,
    'kitchen': 4,
    'boardroom': 3, 'conference': 3,
    'reception': 3,
    'dining': 2,
    'banquette': 2
}
complexity_results = []
for row in data:
    deal_name_lower = row['Deal name'].lower()
    score = 1  # default
    for keyword, value in complexity_map.items():
        if keyword in deal_name_lower:
            score = value
            break
    complexity_results.append({
        "deal_name": row['Deal name'],
        "complexity_score": score
    })

ground_truth['MF-012'] = {
    "action": "create_property_and_populate",
    "property_name": "project_complexity",
    "property_type": "number",
    "affected_deals": len(data),
    "sample_values": complexity_results[:10]
}
print(f"  ✓ {len(data)} deals to score\n")

# MF-013: Account priority by lifetime value
print("MF-013: Account priority")
company_totals = defaultdict(float)
for row in data:
    company_totals[row['Company name']] += float(row['Amount'])

priority_results = []
for company, total in company_totals.items():
    if total > 200000:
        priority = 'High'
    elif total > 50000:
        priority = 'Medium'
    else:
        priority = 'Low'
    priority_results.append({"company": company, "lifetime_value": total, "priority": priority})

ground_truth['MF-013'] = {
    "action": "create_property_and_populate",
    "property_name": "account_priority",
    "property_type": "dropdown",
    "options": ["High", "Medium", "Low"],
    "affected_companies": len(company_totals),
    "distribution": {
        "High": sum(1 for r in priority_results if r['priority'] == 'High'),
        "Medium": sum(1 for r in priority_results if r['priority'] == 'Medium'),
        "Low": sum(1 for r in priority_results if r['priority'] == 'Low')
    }
}
print(f"  ✓ {len(company_totals)} companies to classify\n")

# MF-014: Upgrade lifecycle to customer on closed-won
print("MF-014: Upgrade to customer")
closedwon_contacts = set()
for row in data:
    if row['Deal stage'].lower() == 'closedwon':
        closedwon_contacts.add(row['Contact email'])

ground_truth['MF-014'] = {
    "action": "update_contacts",
    "new_lifecycle_stage": "customer",
    "affected_contacts": len(closedwon_contacts),
    "contact_emails": sorted(list(closedwon_contacts))
}
print(f"  ✓ {len(closedwon_contacts)} contacts to upgrade\n")

# MF-028: Architect vs designer win rates
print("MF-028: Win rates")
architect_stats = {"total": 0, "won": 0}
designer_stats = {"total": 0, "won": 0}

for row in data:
    if row['Company client type'] == 'Architect':
        architect_stats["total"] += 1
        if row['Deal stage'].lower() == 'closedwon':
            architect_stats["won"] += 1
    elif row['Company client type'] == 'Interior Designer':
        designer_stats["total"] += 1
        if row['Deal stage'].lower() == 'closedwon':
            designer_stats["won"] += 1

ground_truth['MF-028'] = {
    "architect_win_rate": architect_stats["won"] / architect_stats["total"] if architect_stats["total"] > 0 else 0,
    "designer_win_rate": designer_stats["won"] / designer_stats["total"] if designer_stats["total"] > 0 else 0,
    "architect_deals": architect_stats["total"],
    "architect_won": architect_stats["won"],
    "designer_deals": designer_stats["total"],
    "designer_won": designer_stats["won"]
}
print(f"  ✓ Architects: {architect_stats['won']}/{architect_stats['total']}, Designers: {designer_stats['won']}/{designer_stats['total']}\n")

# MF-029: Gross margin percentage property
print("MF-029: Margin percentage")
margin_percentages = []
for row in data:
    amount = float(row['Amount'])
    margin = float(row['Gross margin'])
    pct = (margin / amount * 100) if amount > 0 else 0
    margin_percentages.append({
        "deal_name": row['Deal name'],
        "gross_margin_percent": round(pct, 2)
    })

ground_truth['MF-029'] = {
    "action": "create_property_and_populate",
    "property_name": "gross_margin_percent",
    "property_type": "number",
    "affected_deals": len(data),
    "sample_values": margin_percentages[:10]
}
print(f"  ✓ {len(data)} deals to calculate\n")

# MF-030: VIP architect accounts
print("MF-030: VIP architects")
vip_architects = []
for company, total in company_totals.items():
    company_type = next((row['Company client type'] for row in data if row['Company name'] == company), None)
    if company_type == 'Architect' and total > 350000:
        vip_architects.append({"company": company, "lifetime_value": total})

ground_truth['MF-030'] = {
    "action": "create_property_and_populate",
    "property_name": "vip_account",
    "property_type": "boolean",
    "affected_companies": len(vip_architects),
    "vip_companies": vip_architects
}
print(f"  ✓ {len(vip_architects)} VIP architects\n")

# MF-031: Project status label
print("MF-031: Project status")
status_results = []
for row in data:
    stage = row['Deal stage'].lower()
    if stage in ['closedwon', 'closedlost']:
        status = 'Completed'
    elif stage in ['qualifiedtobuy', 'presentationscheduled', 'decisionmakerboughtin']:
        status = 'Upcoming'
    else:
        status = 'In Production'

    status_results.append({
        "deal_name": row['Deal name'],
        "project_status": status
    })

ground_truth['MF-031'] = {
    "action": "create_property_and_populate",
    "property_name": "project_status",
    "property_type": "dropdown",
    "options": ["Upcoming", "In Production", "Completed"],
    "affected_deals": len(data),
    "distribution": {
        "Upcoming": sum(1 for r in status_results if r['project_status'] == 'Upcoming'),
        "In Production": sum(1 for r in status_results if r['project_status'] == 'In Production'),
        "Completed": sum(1 for r in status_results if r['project_status'] == 'Completed')
    }
}
print(f"  ✓ {len(data)} deals to classify\n")

# MF-032: Revenue segment per company
print("MF-032: Revenue segment")
revenue_segments = []
company_deal_counts = defaultdict(int)
for row in data:
    company_deal_counts[row['Company name']] += 1

for company, total in company_totals.items():
    deal_count = company_deal_counts[company]
    avg_deal = total / deal_count if deal_count > 0 else 0

    if avg_deal > 100000:
        segment = 'Large'
    elif avg_deal > 30000:
        segment = 'Mid'
    else:
        segment = 'Small'

    revenue_segments.append({
        "company": company,
        "avg_deal_amount": avg_deal,
        "segment": segment
    })

ground_truth['MF-032'] = {
    "action": "create_property_and_populate",
    "property_name": "revenue_segment",
    "property_type": "dropdown",
    "options": ["Small", "Mid", "Large"],
    "affected_companies": len(company_totals),
    "distribution": {
        "Small": sum(1 for r in revenue_segments if r['segment'] == 'Small'),
        "Mid": sum(1 for r in revenue_segments if r['segment'] == 'Mid'),
        "Large": sum(1 for r in revenue_segments if r['segment'] == 'Large')
    }
}
print(f"  ✓ {len(company_totals)} companies to segment\n")

# MF-033: Repeat customer flag
print("MF-033: Repeat customers")
repeat_customers = [company for company, count in company_deal_counts.items() if count >= 3]

ground_truth['MF-033'] = {
    "action": "create_property_and_populate",
    "property_name": "repeat_customer",
    "property_type": "boolean",
    "affected_companies": len(repeat_customers),
    "repeat_companies": sorted(repeat_customers)
}
print(f"  ✓ {len(repeat_customers)} repeat customers\n")

# MF-034: Finance review flag on large deposits
print("MF-034: Finance review flag")
large_deposits = [row for row in data if float(row['Deposit amount']) > 60000]

ground_truth['MF-034'] = {
    "action": "create_property_and_populate",
    "property_name": "requires_finance_review",
    "property_type": "boolean",
    "affected_deals": len(large_deposits),
    "deal_names": [row['Deal name'] for row in large_deposits]
}
print(f"  ✓ {len(large_deposits)} deals requiring review\n")

# ============================================================================
# Save results
# ============================================================================

output_file = 'hubspot-data/ground_truth_level123.json'
with open(output_file, 'w') as f:
    json.dump(ground_truth, f, indent=2)

print(f"✅ Ground truth generated for 24 tasks: {output_file}")
print(f"\nSummary:")
print(f"  - Level 1 tasks: 5 (read operations)")
print(f"  - Level 2 tasks: 6 (read with aggregation)")
print(f"  - Level 3 tasks: 13 (write/property operations)")
