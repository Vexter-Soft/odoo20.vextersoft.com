{
    'name': 'Executive Command Center',
    'version': '20.0.1.0.0',
    'category': 'Productivity',
    'summary': 'Multi-company Chairman & Executive Dashboard: projects, milestones, live updates, 1-click task delegation, CRM/RFPs, and real-time finance',
    'description': """
Executive Command Center
========================
Provides a clean, non-technical executive dashboard designed for group leadership across one or multiple companies:

* Single-company or consolidated All-Companies scope switcher
* Executive KPI strip: active projects, open/overdue tasks, milestones due, Chairman requests, CRM/RFP pipeline, and real-time invoiced totals
* Per-company operational snapshot (projects, open tasks, headcount, invoiced, receivables, payables, expenses)
* Active projects portfolio with health status, milestone progress, and latest executive update excerpt
* Live Executive Updates feed across all permitted projects
* One-click "Assign Task" modal tagging tasks as Chairman Request and assigning directly to project leads
* Zero dummy/sample financial data — shows exact database figures in each company's real currency
""",
    'author': 'Vexter Soft',
    'website': 'https://odoo20.vextersoft.com',
    'license': 'LGPL-3',
    'depends': ['project', 'account', 'crm', 'mail'],
    'data': [
        'views/executive_hub_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'vexter_executive_hub/static/src/dashboard/executive_dashboard.js',
            'vexter_executive_hub/static/src/dashboard/executive_dashboard.xml',
            'vexter_executive_hub/static/src/dashboard/executive_dashboard.scss',
        ],
    },
    'installable': True,
    'application': True,
}
