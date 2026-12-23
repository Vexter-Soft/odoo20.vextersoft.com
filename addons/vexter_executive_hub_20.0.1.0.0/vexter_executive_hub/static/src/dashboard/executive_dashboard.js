import { Component, onWillStart, proxy, useProps } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";

export class ExecutiveDashboard extends Component {
    static template = "vexter_executive_hub.ExecutiveDashboard";

    props = useProps({ ...standardActionServiceProps });

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.state = proxy({
            data: null,
            loading: true,
            selectedCompanyIds: null, // null = all allowed companies
            showAssignModal: false,
            submitting: false,
            form: {
                project_id: "",
                name: "",
                description: "",
                user_id: "",
                priority: "2",
                date_deadline: "",
            },
        });
        onWillStart(() => this.load());
    }

    async load() {
        this.state.loading = true;
        const companyArg = this.state.selectedCompanyIds ? [this.state.selectedCompanyIds] : [null];
        this.state.data = await this.orm.call("vexter.executive.hub", "get_dashboard_data", companyArg);
        this.state.loading = false;
    }

    async selectAllCompanies() {
        this.state.selectedCompanyIds = null;
        await this.load();
    }

    async selectCompany(companyId) {
        this.state.selectedCompanyIds = [companyId];
        await this.load();
    }

    get scopedCompanyDomain() {
        const ids = this.state.data?.selected_company_ids || [];
        if (!ids.length) {
            return [];
        }
        return ["|", ["company_id", "in", ids], ["company_id", "=", false]];
    }

    openKpi(kpi) {
        if (kpi.key === "projects") {
            return this.action.doAction(
                {
                    type: "ir.actions.act_window",
                    name: _t("Active Projects"),
                    res_model: "project.project",
                    views: [[false, "kanban"], [false, "list"], [false, "form"]],
                    domain: [["active", "=", true], ...this.scopedCompanyDomain],
                },
                { onClose: () => this.load() }
            );
        }
        if (kpi.key === "open_tasks") {
            return this.action.doAction(
                {
                    type: "ir.actions.act_window",
                    name: _t("Open Tasks"),
                    res_model: "project.task",
                    views: [[false, "list"], [false, "kanban"], [false, "form"]],
                    domain: [["active", "=", true], ["is_closed", "=", false], ["project_id", "!=", false]],
                },
                { onClose: () => this.load() }
            );
        }
        if (kpi.key === "milestones") {
            return this.action.doAction(
                {
                    type: "ir.actions.act_window",
                    name: _t("Project Milestones"),
                    res_model: "project.milestone",
                    views: [[false, "list"], [false, "form"]],
                    domain: [["is_reached", "=", false]],
                },
                { onClose: () => this.load() }
            );
        }
        if (kpi.key === "chairman_requests") {
            const ids = this.state.data?.chairman_task_ids || [];
            return this.action.doAction(
                {
                    type: "ir.actions.act_window",
                    name: _t("Chairman / Delegated Requests"),
                    res_model: "project.task",
                    views: [[false, "list"], [false, "kanban"], [false, "form"]],
                    domain: ids.length ? [["id", "in", ids]] : [["id", "=", -1]],
                },
                { onClose: () => this.load() }
            );
        }
        if (kpi.key === "crm") {
            return this.action.doAction(
                {
                    type: "ir.actions.act_window",
                    name: _t("Open Opportunities"),
                    res_model: "crm.lead",
                    views: [[false, "kanban"], [false, "list"], [false, "form"]],
                    domain: [["active", "=", true], ["type", "=", "opportunity"], ["probability", "<", 100]],
                },
                { onClose: () => this.load() }
            );
        }
        if (kpi.key === "finance") {
            return this.openInvoices();
        }
    }

    openInvoices() {
        return this.action.doAction(
            {
                type: "ir.actions.act_window",
                name: _t("Invoices & Bills"),
                res_model: "account.move",
                views: [[false, "list"], [false, "kanban"], [false, "form"]],
                domain: [["move_type", "in", ["out_invoice", "out_refund", "in_invoice", "in_refund"]]],
            },
            { onClose: () => this.load() }
        );
    }

    openProjectTasks(projectId, projectName) {
        return this.action.doAction(
            {
                type: "ir.actions.act_window",
                name: projectName,
                res_model: "project.task",
                views: [[false, "kanban"], [false, "list"], [false, "form"]],
                domain: [["project_id", "=", projectId]],
                context: { default_project_id: projectId },
            },
            { onClose: () => this.load() }
        );
    }

    openTask(taskId) {
        return this.action.doAction(
            {
                type: "ir.actions.act_window",
                res_model: "project.task",
                res_id: taskId,
                views: [[false, "form"]],
            },
            { onClose: () => this.load() }
        );
    }

    openUpdate(updateId) {
        return this.action.doAction(
            {
                type: "ir.actions.act_window",
                res_model: "project.update",
                res_id: updateId,
                views: [[false, "form"]],
            },
            { onClose: () => this.load() }
        );
    }

    openAssignModal() {
        const projects = this.state.data?.assignable_projects || [];
        const firstProj = projects[0];
        this.state.form = {
            project_id: firstProj ? String(firstProj.id) : "",
            name: "",
            description: "",
            user_id: firstProj?.manager_id ? String(firstProj.manager_id) : "",
            priority: "2",
            date_deadline: "",
        };
        this.state.showAssignModal = true;
    }

    openProjects() {
        this.state.showAssignModal = false;
        return this.action.doAction(
            {
                type: "ir.actions.act_window",
                name: _t("Projects"),
                res_model: "project.project",
                views: [[false, "kanban"], [false, "list"], [false, "form"]],
                domain: [["active", "=", true], ...this.scopedCompanyDomain],
            },
            { onClose: () => this.load() }
        );
    }

    updateField(field, value) {
        this.state.form[field] = value;
    }

    closeAssignModal() {
        this.state.showAssignModal = false;
    }

    onProjectChange(ev) {
        const pid = ev.target.value;
        this.state.form.project_id = pid;
        const proj = (this.state.data?.assignable_projects || []).find((p) => String(p.id) === pid);
        if (proj?.manager_id) {
            this.state.form.user_id = String(proj.manager_id);
        }
    }

    async submitTask(ev) {
        ev.preventDefault();
        if (!this.state.form.name.trim() || !this.state.form.project_id) {
            this.notification.add(_t("Please select a project and enter a task title."), { type: "warning" });
            return;
        }
        this.state.submitting = true;
        try {
            const res = await this.orm.call("vexter.executive.hub", "create_chairman_task", [], {
                project_id: Number(this.state.form.project_id),
                name: this.state.form.name.trim(),
                description: this.state.form.description.trim(),
                user_id: this.state.form.user_id ? Number(this.state.form.user_id) : false,
                priority: this.state.form.priority,
                date_deadline: this.state.form.date_deadline || false,
            });
            this.state.showAssignModal = false;
            this.notification.add(_t("Task '%s' added to %s.", res.name, res.project_name), {
                type: "success",
            });
            await this.load();
        } finally {
            this.state.submitting = false;
        }
    }

    badgeClass(tone) {
        return `text-bg-${tone || "secondary"}`;
    }

    progressClass(progress) {
        if (progress >= 75) {
            return "bg-success";
        }
        if (progress >= 35) {
            return "bg-primary";
        }
        return "bg-warning";
    }
}

registry.category("actions").add("vexter_executive_hub.dashboard", ExecutiveDashboard);
