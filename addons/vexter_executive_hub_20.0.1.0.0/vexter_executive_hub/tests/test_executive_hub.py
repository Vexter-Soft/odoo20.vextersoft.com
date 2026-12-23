from datetime import timedelta

from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestExecutiveHub(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pkr = cls.env.ref('base.PKR', raise_if_not_found=False) or cls.env.company.currency_id
        cls.usd = cls.env.ref('base.USD', raise_if_not_found=False) or cls.env.company.currency_id

        cls.company_a = cls.env['res.company'].create({
            'name': 'Vexter Test Co',
            'currency_id': cls.pkr.id,
        })
        cls.company_b = cls.env['res.company'].create({
            'name': 'IZOC Test Co',
            'currency_id': cls.usd.id,
        })
        cls.env.user.write({'company_ids': [(4, cls.company_a.id), (4, cls.company_b.id)]})

        cls.lead_user = cls.env['res.users'].create({
            'name': 'Test Manager',
            'login': 'exec_hub_mgr_test',
            'email': 'exec_hub_mgr_test@example.com',
            'company_id': cls.company_a.id,
            'company_ids': [(6, 0, [cls.company_a.id, cls.company_b.id])],
        })

        cls.proj_a = cls.env['project.project'].create({
            'name': 'Vexter Test Project',
            'company_id': cls.company_a.id,
            'user_id': cls.lead_user.id,
            'allow_milestones': True,
        })
        cls.proj_b = cls.env['project.project'].create({
            'name': 'IZOC Test Project',
            'company_id': cls.company_b.id,
            'user_id': cls.lead_user.id,
            'allow_milestones': True,
        })

        cls.stage_progress = cls.env['project.task.type'].create({
            'name': 'In Progress',
            'sequence': 20,
            'fold': False,
            'project_ids': [(6, 0, [cls.proj_a.id, cls.proj_b.id])],
        })
        cls.stage_done = cls.env['project.task.type'].create({
            'name': 'Done',
            'sequence': 30,
            'fold': True,
            'project_ids': [(6, 0, [cls.proj_a.id, cls.proj_b.id])],
        })
        # Ensure deterministic stage set without Odoo's auto-created duplicate stages
        cls.proj_a.type_ids = [(6, 0, [cls.stage_progress.id, cls.stage_done.id])]
        cls.proj_b.type_ids = [(6, 0, [cls.stage_progress.id, cls.stage_done.id])]

        today = fields.Date.context_today(cls.env['project.milestone'])
        cls.env['project.milestone'].create({
            'name': 'Phase 1 Done',
            'project_id': cls.proj_a.id,
            'is_reached': True,
            'reached_date': today,
        })
        cls.env['project.milestone'].create({
            'name': 'Phase 2 Launch',
            'project_id': cls.proj_a.id,
            'is_reached': False,
            'deadline': today + timedelta(days=3),
        })

        cls.env['project.task'].create({
            'name': 'Done Task',
            'project_id': cls.proj_a.id,
            'stage_id': cls.stage_done.id,
            'state': '1_done',
        })
        cls.env['project.task'].create({
            'name': 'Open Task A',
            'project_id': cls.proj_a.id,
            'stage_id': cls.stage_progress.id,
            'state': '01_in_progress',
        })
        cls.env['project.task'].create({
            'name': 'Open Task B',
            'project_id': cls.proj_b.id,
            'stage_id': cls.stage_progress.id,
            'state': '01_in_progress',
        })
        cls.env['project.update'].create({
            'name': 'Weekly Brief',
            'project_id': cls.proj_a.id,
            'status': 'on_track',
            'progress': 65,
            'description': '<p>All core deliverables <b>on track</b> for launch.</p>',
            'user_id': cls.lead_user.id,
        })

    def test_clean_slate_and_company_scoping(self):
        Hub = self.env['vexter.executive.hub']

        # Consolidated across both test companies
        all_data = Hub.get_dashboard_data([self.company_a.id, self.company_b.id])
        self.assertEqual(len(all_data['projects']), 2)
        self.assertFalse(all_data['finance_summary']['has_data'])
        self.assertEqual(all_data['finance_summary']['move_count'], 0)

        # Single-company filter isolates Company A cleanly
        co_a_data = Hub.get_dashboard_data([self.company_a.id])
        self.assertEqual(len(co_a_data['projects']), 1)
        row = co_a_data['projects'][0]
        self.assertEqual(row['name'], 'Vexter Test Project')
        self.assertEqual(row['progress'], 65)
        self.assertEqual(row['milestone_count'], 2)
        self.assertEqual(row['milestone_count_reached'], 1)
        self.assertEqual(row['next_milestone_name'], 'Phase 2 Launch')
        self.assertIn('on track', row['latest_update_excerpt'])
        self.assertNotIn('<b>', row['latest_update_excerpt'])
        self.assertFalse(co_a_data['finance_summary']['has_data'])

    def test_create_chairman_task(self):
        Hub = self.env['vexter.executive.hub']
        with self.assertRaises(ValidationError):
            Hub.create_chairman_task(self.proj_a.id, '   ')

        res = Hub.create_chairman_task(
            project_id=self.proj_a.id,
            name='Share status on pilot launch',
            description='Need update before Friday call.\nKeep brief.',
            priority='3',
        )
        task = self.env['project.task'].browse(res['id'])
        self.assertEqual(task.project_id, self.proj_a)
        self.assertEqual(task.user_ids, self.lead_user)
        self.assertEqual(task.stage_id, self.stage_progress)
        self.assertEqual(task.priority, '3')
        self.assertIn('Chairman Request', task.tag_ids.mapped('name'))
        self.assertIn('Friday call', task.description)

        data = Hub.get_dashboard_data([self.company_a.id])
        self.assertIn(task.id, [t['id'] for t in data['chairman_tasks']])
