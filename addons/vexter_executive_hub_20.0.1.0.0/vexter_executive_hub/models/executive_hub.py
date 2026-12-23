from collections import defaultdict
from datetime import timedelta

from markupsafe import Markup, escape

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, ValidationError
from odoo.tools import html2plaintext
from odoo.tools.misc import format_amount, format_date

STATUS_LABELS = {
    'on_track': 'On Track',
    'at_risk': 'At Risk',
    'off_track': 'Off Track',
    'on_hold': 'On Hold',
    'done': 'Complete',
    'to_define': 'Set Status',
}

STATUS_TONES = {
    'on_track': 'success',
    'at_risk': 'warning',
    'off_track': 'danger',
    'on_hold': 'secondary',
    'done': 'info',
    'to_define': 'light',
}


def _excerpt(html_content, limit=180):
    text = ' '.join((html2plaintext(html_content or '')).split())
    if len(text) > limit:
        return text[:limit - 1].rstrip() + '…'
    return text


class ExecutiveHub(models.AbstractModel):
    _name = 'vexter.executive.hub'
    _description = 'Executive Command Center Data Provider'

    def _resolve_companies(self, company_ids=None):
        allowed = self.env.user.company_ids.sorted('name')
        if not company_ids:
            return allowed
        requested = {int(cid) for cid in company_ids if cid}
        selected = allowed.filtered(lambda c: c.id in requested)
        return selected or allowed

    def _format_currency_map(self, env_currency_totals, fallback_currency):
        if not env_currency_totals:
            return format_amount(self.env, 0.0, fallback_currency)
        parts = [
            format_amount(self.env, amount, currency)
            for currency, amount in env_currency_totals.items()
        ]
        return ' / '.join(parts)

    def _finance_totals_for_companies(self, companies, year_start):
        """Return real posted invoice/bill/expense totals grouped by company & currency.

        Zero dummy/sample data is ever synthesized.
        """
        per_company = {}
        by_currency = defaultdict(lambda: {
            'invoiced_ytd': 0.0,
            'receivable': 0.0,
            'payable': 0.0,
            'expenses_ytd': 0.0,
            'move_count': 0,
            'expense_count': 0,
        })
        has_account_access = self.env['account.move'].has_access('read')
        has_expense_model = 'hr.expense' in self.env and self.env['hr.expense'].has_access('read')

        for company in companies:
            per_company[company.id] = {
                'invoiced_ytd': 0.0,
                'receivable': 0.0,
                'payable': 0.0,
                'expenses_ytd': 0.0,
                'move_count': 0,
                'expense_count': 0,
            }

        if has_account_access and companies:
            moves = self.env['account.move'].search([
                ('company_id', 'in', companies.ids),
                ('state', '=', 'posted'),
                ('move_type', 'in', ('out_invoice', 'out_refund', 'in_invoice', 'in_refund')),
            ])
            for move in moves:
                comp_id = move.company_id.id
                currency = move.company_id.currency_id
                c_bucket = per_company[comp_id]
                g_bucket = by_currency[currency]
                c_bucket['move_count'] += 1
                g_bucket['move_count'] += 1

                if move.move_type in ('out_invoice', 'out_refund'):
                    if move.invoice_date and move.invoice_date >= year_start:
                        c_bucket['invoiced_ytd'] += move.amount_total_signed
                        g_bucket['invoiced_ytd'] += move.amount_total_signed
                    c_bucket['receivable'] += move.amount_residual_signed
                    g_bucket['receivable'] += move.amount_residual_signed
                else:
                    # Vendor bills carry negative signed values in Odoo
                    payable = -move.amount_residual_signed
                    c_bucket['payable'] += payable
                    g_bucket['payable'] += payable

        if has_expense_model and companies:
            Expense = self.env['hr.expense']
            exp_domain = [('company_id', 'in', companies.ids)]
            if 'state' in Expense._fields:
                exp_domain.append(('state', 'not in', ('draft', 'refused')))
            if 'date' in Expense._fields:
                exp_domain.append(('date', '>=', year_start))
            expenses = Expense.search(exp_domain)
            amount_field = 'total_amount' if 'total_amount' in Expense._fields else (
                'total_amount_currency' if 'total_amount_currency' in Expense._fields else None
            )
            for exp in expenses:
                amt = getattr(exp, amount_field, 0.0) if amount_field else 0.0
                comp_id = exp.company_id.id
                currency = exp.company_id.currency_id
                per_company[comp_id]['expenses_ytd'] += amt
                per_company[comp_id]['expense_count'] += 1
                by_currency[currency]['expenses_ytd'] += amt
                by_currency[currency]['expense_count'] += 1

        return per_company, by_currency

    @api.model
    def get_dashboard_data(self, company_ids=None):
        """Return live multi-company executive summary strictly from database records."""
        allowed_companies = self.env.user.company_ids.sorted('name')
        selected_companies = self._resolve_companies(company_ids)
        today = fields.Date.context_today(self)
        now = fields.Datetime.now()
        week_end = today + timedelta(days=7)
        year_start = today.replace(month=1, day=1)

        Project = self.env['project.project']
        Task = self.env['project.task']
        Milestone = self.env['project.milestone']
        Update = self.env['project.update']

        proj_domain = [('active', '=', True)]
        if 'is_template' in Project._fields:
            proj_domain.append(('is_template', '=', False))
        proj_domain.extend([
            '|',
            ('company_id', 'in', selected_companies.ids),
            ('company_id', '=', False),
        ])
        projects = Project.search(proj_domain, order='sequence asc, name asc')

        # Preload open tasks and milestones in batch
        open_tasks_by_project = defaultdict(int)
        overdue_by_project = defaultdict(int)
        open_tasks = Task.search([
            ('project_id', 'in', projects.ids),
            ('is_closed', '=', False),
            ('active', '=', True),
        ])
        for task in open_tasks:
            pid = task.project_id.id
            open_tasks_by_project[pid] += 1
            if task.date_deadline and task.date_deadline < now:
                overdue_by_project[pid] += 1

        milestones = Milestone.search([
            ('project_id', 'in', projects.ids),
        ], order='deadline asc, sequence asc, id asc')
        next_milestone_by_project = {}
        milestones_due_soon = 0
        for ms in milestones:
            if not ms.is_reached:
                if ms.project_id.id not in next_milestone_by_project:
                    next_milestone_by_project[ms.project_id.id] = ms
                if ms.deadline and ms.deadline <= week_end:
                    milestones_due_soon += 1

        # Latest updates per project + global feed
        all_updates = Update.search([
            ('project_id', 'in', projects.ids),
        ], order='date desc, id desc', limit=50)
        latest_update_by_project = {}
        for upd in all_updates:
            if upd.project_id.id not in latest_update_by_project:
                latest_update_by_project[upd.project_id.id] = upd

        project_rows = []
        status_counts = defaultdict(int)
        for proj in projects:
            status = proj.last_update_status or 'to_define'
            status_counts[status] += 1
            ms = next_milestone_by_project.get(proj.id)
            upd = latest_update_by_project.get(proj.id)
            total_tasks = proj.task_count or 0
            closed_tasks = proj.closed_task_count or 0
            progress = round((closed_tasks / total_tasks) * 100) if total_tasks else 0
            if upd and upd.progress:
                progress = upd.progress
            project_rows.append({
                'id': proj.id,
                'name': proj.name,
                'company_id': proj.company_id.id if proj.company_id else False,
                'company_name': proj.company_id.name if proj.company_id else _('Shared'),
                'manager': proj.user_id.name or _('Unassigned'),
                'status': status,
                'status_label': STATUS_LABELS.get(status, status),
                'status_tone': STATUS_TONES.get(status, 'secondary'),
                'progress': progress,
                'task_count': total_tasks,
                'closed_task_count': closed_tasks,
                'open_task_count': open_tasks_by_project[proj.id],
                'overdue_count': overdue_by_project[proj.id],
                'milestone_count': proj.milestone_count or 0,
                'milestone_count_reached': proj.milestone_count_reached or 0,
                'next_milestone_name': ms.name if ms else False,
                'next_milestone_deadline': format_date(self.env, ms.deadline) if (ms and ms.deadline) else False,
                'latest_update_date': format_date(self.env, upd.date) if (upd and upd.date) else False,
                'latest_update_excerpt': _excerpt(upd.description if upd else '', 140),
            })

        recent_updates = [{
            'id': upd.id,
            'name': upd.name,
            'project_id': upd.project_id.id,
            'project_name': upd.project_id.name,
            'company_name': upd.project_id.company_id.name if upd.project_id.company_id else _('Shared'),
            'status': upd.status,
            'status_label': STATUS_LABELS.get(upd.status, upd.status),
            'status_tone': STATUS_TONES.get(upd.status, 'secondary'),
            'progress': upd.progress or 0,
            'date': format_date(self.env, upd.date) if upd.date else '',
            'author': upd.user_id.name or '',
            'excerpt': _excerpt(upd.description, 160),
        } for upd in all_updates[:8]]

        # Chairman / Executive Request queue (tagged 'Chairman Request' OR created by current user)
        chairman_tag = self.env['project.tags'].search([('name', '=', 'Chairman Request')], limit=1)
        cr_or = [('create_uid', '=', self.env.uid)]
        if chairman_tag:
            cr_domain = [
                ('project_id', 'in', projects.ids),
                ('is_closed', '=', False),
                ('active', '=', True),
                '|',
                ('tag_ids', 'in', chairman_tag.ids),
                ('create_uid', '=', self.env.uid),
            ]
        else:
            cr_domain = [
                ('project_id', 'in', projects.ids),
                ('is_closed', '=', False),
                ('active', '=', True),
            ] + cr_or
        chairman_recs = Task.search(cr_domain, order='priority desc, date_deadline asc, id desc', limit=12)
        chairman_tasks = [{
            'id': t.id,
            'name': t.name,
            'project_id': t.project_id.id,
            'project_name': t.project_id.name,
            'stage': t.stage_id.name or '',
            'assignees': ', '.join(t.user_ids.mapped('name')) or _('Unassigned'),
            'priority': t.priority or '0',
            'deadline': format_date(self.env, t.date_deadline.date()) if t.date_deadline else False,
            'is_overdue': bool(t.date_deadline and t.date_deadline < now),
        } for t in chairman_recs]

        # CRM & RFP Pipeline (defensive for optional stratos_crm_rfp fields)
        crm_count = 0
        rfp_open_count = 0
        crm_pipeline_totals = defaultdict(float)
        if self.env['crm.lead'].has_access('read'):
            Lead = self.env['crm.lead']
            leads = Lead.search([
                ('active', '=', True),
                ('type', '=', 'opportunity'),
                ('probability', '<', 100),
                '|',
                ('company_id', 'in', selected_companies.ids),
                ('company_id', '=', False),
            ])
            crm_count = len(leads)
            has_rfp = 'is_international_rfp' in Lead._fields and 'rfp_status' in Lead._fields
            for lead in leads:
                cur = (lead.company_id or self.env.company).currency_id
                crm_pipeline_totals[cur] += lead.expected_revenue or 0.0
                if has_rfp and lead.is_international_rfp and lead.rfp_status != 'submitted':
                    rfp_open_count += 1

        # Real-time finance totals (zero dummy/sample data)
        per_company_fin, by_currency_fin = self._finance_totals_for_companies(selected_companies, year_start)
        # Also compute per-company snapshot across ALL allowed companies for switcher cards
        all_per_company_fin, _unused = self._finance_totals_for_companies(allowed_companies, year_start)
        all_projects = Project.search(
            ([('active', '=', True)] + ([('is_template', '=', False)] if 'is_template' in Project._fields else [])
             + ['|', ('company_id', 'in', allowed_companies.ids), ('company_id', '=', False)])
        )
        all_open_tasks = Task.search([
            ('project_id', 'in', all_projects.ids),
            ('is_closed', '=', False),
            ('active', '=', True),
        ])
        emp_count_by_company = defaultdict(int)
        if 'hr.employee' in self.env and self.env['hr.employee'].has_access('read'):
            for emp in self.env['hr.employee'].search([('company_id', 'in', allowed_companies.ids), ('active', '=', True)]):
                emp_count_by_company[emp.company_id.id] += 1

        company_cards = []
        for comp in allowed_companies:
            c_projects = all_projects.filtered(lambda p: p.company_id.id == comp.id)
            c_tasks = all_open_tasks.filtered(lambda t: t.project_id.company_id.id == comp.id)
            c_overdue = c_tasks.filtered(lambda t: t.date_deadline and t.date_deadline < now)
            fin = all_per_company_fin[comp.id]
            cur = comp.currency_id
            company_cards.append({
                'id': comp.id,
                'name': comp.name,
                'currency': cur.name,
                'selected': comp.id in selected_companies.ids,
                'project_count': len(c_projects),
                'open_tasks': len(c_tasks),
                'overdue_tasks': len(c_overdue),
                'employee_count': emp_count_by_company[comp.id],
                'invoiced_ytd_fmt': format_amount(self.env, fin['invoiced_ytd'], cur),
                'receivable_fmt': format_amount(self.env, fin['receivable'], cur),
                'payable_fmt': format_amount(self.env, fin['payable'], cur),
                'expenses_ytd_fmt': format_amount(self.env, fin['expenses_ytd'], cur),
                'has_finance_data': bool(fin['move_count'] or fin['expense_count']),
            })

        invoiced_map = {cur: vals['invoiced_ytd'] for cur, vals in by_currency_fin.items()}
        receivable_map = {cur: vals['receivable'] for cur, vals in by_currency_fin.items()}
        payable_map = {cur: vals['payable'] for cur, vals in by_currency_fin.items()}
        expense_map = {cur: vals['expenses_ytd'] for cur, vals in by_currency_fin.items()}
        total_moves = sum(v['move_count'] for v in by_currency_fin.values())
        total_expenses = sum(v['expense_count'] for v in by_currency_fin.values())
        fallback_cur = (selected_companies[:1] or self.env.company).currency_id

        finance_summary = {
            'has_data': bool(total_moves or total_expenses),
            'move_count': total_moves,
            'expense_count': total_expenses,
            'invoiced_ytd_fmt': self._format_currency_map(invoiced_map, fallback_cur),
            'receivable_fmt': self._format_currency_map(receivable_map, fallback_cur),
            'payable_fmt': self._format_currency_map(payable_map, fallback_cur),
            'expenses_ytd_fmt': self._format_currency_map(expense_map, fallback_cur),
            'currency_note': fallback_cur.name if len(selected_companies) == 1 else _('By company currency'),
        }

        total_open = sum(open_tasks_by_project.values())
        total_overdue = sum(overdue_by_project.values())
        on_track_count = status_counts['on_track']
        risk_count = status_counts['at_risk'] + status_counts['off_track']

        kpis = [
            {
                'key': 'projects',
                'label': _('Active Projects'),
                'value': str(len(projects)),
                'hint': _('%s on track · %s at risk/off') % (on_track_count, risk_count),
                'tone': 'danger' if status_counts['off_track'] else ('warning' if status_counts['at_risk'] else 'success'),
                'icon': 'folder',
            },
            {
                'key': 'open_tasks',
                'label': _('Open Tasks'),
                'value': str(total_open),
                'hint': _('%s overdue') % total_overdue if total_overdue else _('None overdue'),
                'tone': 'danger' if total_overdue else 'primary',
                'icon': 'check_box',
            },
            {
                'key': 'milestones',
                'label': _('Milestones Due (7d)'),
                'value': str(milestones_due_soon),
                'hint': _('Across selected companies'),
                'tone': 'warning' if milestones_due_soon else 'info',
                'icon': 'flag',
            },
            {
                'key': 'chairman_requests',
                'label': _('Chairman / My Requests'),
                'value': str(len(chairman_recs)),
                'hint': _('Open delegated tasks'),
                'tone': 'info',
                'icon': 'assignment_ind',
            },
            {
                'key': 'crm',
                'label': _('Open Opportunities'),
                'value': str(crm_count),
                'hint': (_('%s open RFP(s)') % rfp_open_count) if rfp_open_count else self._format_currency_map(crm_pipeline_totals, fallback_cur),
                'tone': 'primary',
                'icon': 'trending_up',
            },
            {
                'key': 'finance',
                'label': _('Invoiced YTD'),
                'value': finance_summary['invoiced_ytd_fmt'],
                'hint': _('Live posted entries') if finance_summary['has_data'] else _('Clean slate — no entries yet'),
                'tone': 'success' if finance_summary['has_data'] else 'secondary',
                'icon': 'payments',
            },
        ]

        assignable_users = [{
            'id': u.id,
            'name': u.name,
            'function': u.function or '',
        } for u in self.env['res.users'].sudo().search([
            ('share', '=', False),
            ('active', '=', True),
            ('id', '!=', 1),
        ], order='name asc')]

        assignable_projects = [{
            'id': p.id,
            'name': p.name,
            'company_name': p.company_id.name if p.company_id else _('Shared'),
            'manager_id': p.user_id.id if p.user_id else False,
        } for p in all_projects]

        return {
            'user_name': self.env.user.name,
            'user_title': self.env.user.function or '',
            'today_label': format_date(self.env, today),
            'selected_company_ids': selected_companies.ids,
            'is_all_companies': not company_ids,
            'companies': company_cards,
            'kpis': kpis,
            'projects': project_rows,
            'recent_updates': recent_updates,
            'chairman_tasks': chairman_tasks,
            'chairman_task_ids': chairman_recs.ids,
            'chairman_tag_id': chairman_tag.id if chairman_tag else False,
            'finance_summary': finance_summary,
            'assignable_projects': assignable_projects,
            'assignable_users': assignable_users,
            'has_hr_installed': 'hr.employee' in self.env,
        }

    @api.model
    def create_chairman_task(self, project_id, name, description='', user_id=False, priority='2', date_deadline=False):
        """Create a tagged 'Chairman Request' task directly from the Executive Hub."""
        title = (name or '').strip()
        if not title:
            raise ValidationError(_('Please enter a task title.'))
        if not project_id:
            raise ValidationError(_('Please select a project.'))

        project = self.env['project.project'].browse(int(project_id)).exists()
        if not project:
            raise ValidationError(_('Selected project does not exist.'))
        if project.company_id and project.company_id not in self.env.user.company_ids:
            raise AccessError(_('You do not have access to this project company.'))

        tag = self.env['project.tags'].sudo().search([('name', '=', 'Chairman Request')], limit=1)
        if not tag:
            tag = self.env['project.tags'].sudo().create({
                'name': 'Chairman Request',
                'color': 1,
            })

        stages = self.env['project.task.type'].search([
            ('project_ids', 'in', project.id),
            ('fold', '=', False),
        ], order='sequence asc, id asc')
        in_progress_stage = stages.filtered(lambda s: s.name.lower() == 'in progress')[:1]
        stage = in_progress_stage or stages[:1]

        assignee_id = int(user_id) if user_id else (project.user_id.id if project.user_id else False)
        desc_text = (description or '').strip()
        desc_html = Markup('<p>%s</p>') % escape(desc_text).replace('\n', Markup('<br/>')) if desc_text else False

        vals = {
            'name': title,
            'project_id': project.id,
            'description': desc_html,
            'priority': priority if priority in ('0', '1', '2', '3') else '2',
            'tag_ids': [(4, tag.id)],
            'state': '01_in_progress',
        }
        if stage:
            vals['stage_id'] = stage.id
        if assignee_id:
            vals['user_ids'] = [(6, 0, [assignee_id])]
        if date_deadline:
            vals['date_deadline'] = f'{date_deadline} 17:00:00' if len(str(date_deadline)) == 10 else date_deadline

        task = self.env['project.task'].create(vals)
        return {
            'id': task.id,
            'name': task.name,
            'project_id': project.id,
            'project_name': project.name,
        }
