import { useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { api } from "@/lib/api/client";
import * as H from "@/lib/api/hooks";

type ChecklistItem = {
  id: string; category: "task" | "document"; title: string; description: string;
  required: boolean; status: "pending" | "completed" | "waived";
  evidence_reference: string; waiver_reason: string; sort_order: number;
};
type OnboardingCase = {
  id: string; employee_id: string; employee_code: string; employee_name: string;
  joining_date: string; department: string; designation: string; branch_id: string | null;
  manager_employee_id: string | null;
  status: "in_progress" | "pending_approval" | "returned" | "completed" | "cancelled";
  created_by: string; submitted_by: string | null; submitted_at: string | null;
  decided_by: string | null; decided_at: string | null; decision_reason: string;
  completed_at: string | null; cancelled_at: string | null; cancellation_reason: string;
  checklist_items: ChecklistItem[];
};
type Branch = { id: string; code: string; name: string; active: boolean };
type NewItem = { category: "task" | "document"; title: string; required: boolean };

const statusLabel: Record<OnboardingCase["status"], string> = {
  in_progress: "In progress", pending_approval: "Pending approval", returned: "Returned",
  completed: "Completed", cancelled: "Cancelled",
};

export function HrOnboardingPanel({ canManage }: { canManage: boolean }) {
  const employees = H.useEmployees(true);
  const [cases, setCases] = useState<OnboardingCase[]>([]);
  const [branches, setBranches] = useState<Branch[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({ employee_id: "", department: "", designation: "", branch_id: "", manager_employee_id: "" });
  const [newItem, setNewItem] = useState<NewItem>({ category: "task", title: "", required: true });
  const [evidence, setEvidence] = useState<Record<string, string>>({});
  const [waiverReason, setWaiverReason] = useState("");
  const [reason, setReason] = useState("");

  const selected = useMemo(() => cases.find((row) => row.id === selectedId) ?? null, [cases, selectedId]);
  const employeeRows = employees.data ?? [];
  const selectedEmployee = employeeRows.find((row) => row.id === form.employee_id);

  const load = async () => {
    try {
      const [caseRows, branchRows] = await Promise.all([
        api.get<OnboardingCase[]>("/hr/onboarding?limit=200"),
        api.get<Branch[]>("/hr/branches"),
      ]);
      setCases(caseRows);
      setBranches(branchRows);
      setForm((current) => ({
        ...current,
        branch_id: current.branch_id || (branchRows.length === 1 ? branchRows[0]?.id ?? "" : ""),
      }));
      setSelectedId((current) => current && caseRows.some((row) => row.id === current) ? current : caseRows[0]?.id ?? "");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not load onboarding records");
    }
  };
  useEffect(() => { void load(); }, []);
  useEffect(() => {
    if (!selectedEmployee) return;
    setForm((current) => ({
      ...current,
      department: current.department || selectedEmployee.department || "",
      designation: current.designation || selectedEmployee.designation || "",
    }));
  }, [selectedEmployee]);

  const mutate = async (action: () => Promise<unknown>, success: string) => {
    setBusy(true);
    try { await action(); toast.success(success); await load(); }
    catch (error) { toast.error(error instanceof Error ? error.message : "Onboarding action failed"); }
    finally { setBusy(false); }
  };

  const createCase = async () => {
    if (!form.employee_id || !form.department.trim()) { toast.error("Choose an employee and enter the proposed department"); return; }
    await mutate(async () => {
      const created = await api.post<OnboardingCase>("/hr/onboarding", {
        employee_id: form.employee_id, department: form.department, designation: form.designation,
        branch_id: form.branch_id || null, manager_employee_id: form.manager_employee_id || null,
        checklist_items: [
          { category: "document", title: "Identity proof", required: true, sort_order: 10 },
          { category: "document", title: "Signed employment documents", required: true, sort_order: 20 },
          { category: "task", title: "Safety and workplace orientation", required: true, sort_order: 30 },
          { category: "task", title: "Issue ID card and access items", required: true, sort_order: 40 },
        ],
      });
      setSelectedId(created.id);
      setForm({ employee_id: "", department: "", designation: "", branch_id: "", manager_employee_id: "" });
    }, "Onboarding case created");
  };

  const addChecklistItem = async () => {
    if (!selected || !newItem.title.trim()) return;
    await mutate(() => api.post("/hr/onboarding/" + selected.id + "/checklist", {
      ...newItem, title: newItem.title.trim(), description: "", sort_order: selected.checklist_items.length * 10 + 50,
    }), "Checklist item added");
    setNewItem({ category: "task", title: "", required: true });
  };

  const updateItem = async (item: ChecklistItem, status: "completed" | "waived") => {
    const evidenceReference = evidence[item.id] ?? item.evidence_reference ?? "";
    if (status === "completed" && item.category === "document" && !evidenceReference.trim()) {
      toast.error("Enter an evidence reference before completing a document item"); return;
    }
    const itemWaiverReason = status === "waived" ? waiverReason.trim() : "";
    if (status === "waived" && !itemWaiverReason) { toast.error("Enter a reason before waiving this item"); return; }
    await mutate(() => api.patch("/hr/onboarding/" + selected!.id + "/checklist/" + item.id, {
      status, evidence_reference: evidenceReference, waiver_reason: itemWaiverReason,
    }), status === "completed" ? "Checklist item completed" : "Checklist item waived");
    setWaiverReason("");
  };

  const submitCase = async () => { if (selected) await mutate(() => api.post("/hr/onboarding/" + selected.id + "/submit"), "Onboarding submitted for approval"); };
  const approveCase = async () => { if (selected) await mutate(() => api.post("/hr/onboarding/" + selected.id + "/approve"), "Onboarding approved and organisation assignment created"); };
  const returnCase = async () => {
    if (!selected || !reason.trim()) { toast.error("Enter a return reason"); return; }
    await mutate(() => api.post("/hr/onboarding/" + selected.id + "/return", { reason: reason.trim() }), "Onboarding returned for correction");
    setReason("");
  };
  const cancelCase = async () => {
    if (!selected || !reason.trim()) { toast.error("Enter a cancellation reason"); return; }
    await mutate(() => api.post("/hr/onboarding/" + selected.id + "/cancel", { reason: reason.trim() }), "Onboarding cancelled");
    setReason("");
  };

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-lg font-semibold">Employee Onboarding</h2>
        <p className="text-sm text-muted-foreground">Track joining tasks and required documents. Approval applies the effective-dated department, branch and manager placement. Evidence is a reference only; file upload is not part of this release.</p>
      </div>
      {canManage ? (
        <section className="space-y-3 rounded-lg border p-4">
          <h3 className="font-semibold">Start onboarding</h3>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            <label className="space-y-1 text-sm"><span>Employee *</span>
              <select className="h-9 w-full rounded-md border bg-background px-3" value={form.employee_id} onChange={(event) => {
                const employee = employeeRows.find((row) => row.id === event.target.value);
                setForm({ ...form, employee_id: event.target.value, department: employee?.department ?? "", designation: employee?.designation ?? "" });
              }}>
                <option value="">Select employee</option>
                {employeeRows.filter((row) => row.active && row.joining_date).map((row) => <option key={row.id} value={row.id}>{row.emp_code} · {row.name} · {row.joining_date}</option>)}
              </select>
            </label>
            <label className="space-y-1 text-sm"><span>Department *</span><Input value={form.department} onChange={(event) => setForm({ ...form, department: event.target.value })} /></label>
            <label className="space-y-1 text-sm"><span>Designation</span><Input value={form.designation} onChange={(event) => setForm({ ...form, designation: event.target.value })} /></label>
            <label className="space-y-1 text-sm"><span>Branch</span>
              <select className="h-9 w-full rounded-md border bg-background px-3" value={form.branch_id} onChange={(event) => setForm({ ...form, branch_id: event.target.value })}>
                <option value="">No branch</option>
                {branches.filter((row) => row.active).map((row) => <option key={row.id} value={row.id}>{row.code} · {row.name}</option>)}
              </select>
            </label>
            <label className="space-y-1 text-sm"><span>Reporting manager</span>
              <select className="h-9 w-full rounded-md border bg-background px-3" value={form.manager_employee_id} onChange={(event) => setForm({ ...form, manager_employee_id: event.target.value })}>
                <option value="">No manager</option>
                {employeeRows.filter((row) => row.active && row.id !== form.employee_id).map((row) => <option key={row.id} value={row.id}>{row.emp_code} · {row.name}</option>)}
              </select>
            </label>
          </div>
          <p className="text-xs text-muted-foreground">Joining date is taken from the employee master and cannot be changed here.</p>
          <Button size="sm" disabled={busy || employees.isLoading || !form.employee_id || !form.department.trim()} onClick={() => void createCase()}>Create onboarding case</Button>
        </section>
      ) : null}

      <div className="grid gap-4 lg:grid-cols-[minmax(260px,0.8fr)_minmax(0,1.5fr)]">
        <section className="overflow-hidden rounded-lg border">
          <div className="border-b p-3"><h3 className="font-semibold">Onboarding queue</h3><p className="text-xs text-muted-foreground">{cases.length} cases loaded</p></div>
          <div className="max-h-[620px] divide-y overflow-auto">
            {cases.map((row) => (
              <button key={row.id} type="button" onClick={() => { setSelectedId(row.id); setReason(""); }}
                className={"block w-full px-3 py-3 text-left hover:bg-muted/40 " + (selectedId === row.id ? "bg-muted/60" : "")}>
                <div className="flex items-center justify-between gap-2"><span className="font-medium">{row.employee_name}</span><span className="text-xs text-muted-foreground">{statusLabel[row.status]}</span></div>
                <p className="mt-1 text-xs text-muted-foreground">{row.employee_code} · {row.department} · {row.joining_date}</p>
              </button>
            ))}
            {cases.length === 0 ? <p className="p-4 text-sm text-muted-foreground">No onboarding cases found.</p> : null}
          </div>
        </section>

        {selected ? (
          <section className="space-y-4 rounded-lg border p-4">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div><h3 className="font-semibold">{selected.employee_name} · {selected.employee_code}</h3><p className="text-sm text-muted-foreground">Joining {selected.joining_date} · {selected.department} · {statusLabel[selected.status]}</p></div>
              <span className="rounded-md border px-2 py-1 text-xs">{selected.status.replaceAll("_", " ")}</span>
            </div>
            <div className="grid gap-2 text-sm sm:grid-cols-3">
              <p><span className="text-muted-foreground">Designation:</span> {selected.designation || "—"}</p>
              <p><span className="text-muted-foreground">Branch:</span> {branches.find((row) => row.id === selected.branch_id)?.name ?? "Not set"}</p>
              <p><span className="text-muted-foreground">Manager:</span> {employeeRows.find((row) => row.id === selected.manager_employee_id)?.name ?? "Not set"}</p>
            </div>
            <div className="space-y-2">
              <h4 className="font-medium">Joining checklist</h4>
              {canManage && ["in_progress", "returned"].includes(selected.status) ? <Input value={waiverReason} onChange={(event) => setWaiverReason(event.target.value)} placeholder="Waiver reason (required when waiving an item)" /> : null}
              {selected.checklist_items.map((item) => (
                <div key={item.id} className="space-y-2 rounded-md border p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div><p className="text-sm font-medium">{item.title} {item.required ? <span className="text-destructive">*</span> : null}</p><p className="text-xs text-muted-foreground">{item.category} · {item.required ? "Required" : "Optional"} · {item.status}</p></div>
                    {canManage && ["in_progress", "returned"].includes(selected.status) ? (
                      <div className="flex gap-2">
                        <Button size="sm" variant="outline" disabled={busy || item.status === "completed"} onClick={() => void updateItem(item, "completed")}>Complete</Button>
                        <Button size="sm" variant="ghost" disabled={busy || item.status === "waived"} onClick={() => void updateItem(item, "waived")}>Waive</Button>
                      </div>
                    ) : null}
                  </div>
                  {item.category === "document" && ["in_progress", "returned"].includes(selected.status) ? (
                    <Input placeholder="Evidence reference (document service link / record ID)" value={evidence[item.id] ?? item.evidence_reference} onChange={(event) => setEvidence({ ...evidence, [item.id]: event.target.value })} disabled={!canManage || busy} />
                  ) : null}
                  {item.waiver_reason ? <p className="text-xs text-muted-foreground">Waiver: {item.waiver_reason}</p> : null}
                </div>
              ))}
              {selected.checklist_items.length === 0 ? <p className="text-sm text-muted-foreground">No checklist items configured.</p> : null}
            </div>

            {canManage && ["in_progress", "returned"].includes(selected.status) ? (
              <div className="space-y-2 rounded-md border border-dashed p-3">
                <h4 className="text-sm font-medium">Add checklist item</h4>
                <div className="grid gap-2 sm:grid-cols-[140px_1fr_auto]">
                  <select className="h-9 rounded-md border bg-background px-2 text-sm" value={newItem.category} onChange={(event) => setNewItem({ ...newItem, category: event.target.value as NewItem["category"] })}><option value="task">Task</option><option value="document">Document</option></select>
                  <Input placeholder="Checklist title" value={newItem.title} onChange={(event) => setNewItem({ ...newItem, title: event.target.value })} />
                  <Button size="sm" variant="outline" disabled={busy || !newItem.title.trim()} onClick={() => void addChecklistItem()}>Add item</Button>
                </div>
                <label className="flex items-center gap-2 text-xs"><input type="checkbox" checked={newItem.required} onChange={(event) => setNewItem({ ...newItem, required: event.target.checked })} /> Required before submission</label>
              </div>
            ) : null}

            {canManage && selected.status !== "completed" && selected.status !== "cancelled" ? (
              <div className="space-y-2 border-t pt-3">
                {selected.status === "pending_approval" ? (
                  <div className="flex flex-wrap gap-2">
                    <Button size="sm" disabled={busy} onClick={() => void approveCase()}>Approve onboarding</Button>
                    <Button size="sm" variant="outline" disabled={busy || !reason.trim()} onClick={() => void returnCase()}>Return for correction</Button>
                  </div>
                ) : (
                  <div className="flex flex-wrap gap-2">
                    <Button size="sm" disabled={busy} onClick={() => void submitCase()}>Submit for approval</Button>
                    <Button size="sm" variant="outline" disabled={busy || !reason.trim()} onClick={() => void cancelCase()}>Cancel case</Button>
                  </div>
                )}
                {selected.status === "pending_approval" || selected.status === "in_progress" || selected.status === "returned" ? (
                  <Input value={reason} onChange={(event) => setReason(event.target.value)} placeholder={selected.status === "pending_approval" ? "Return reason" : "Cancellation reason"} />
                ) : null}
                <p className="text-xs text-muted-foreground">The submitter cannot approve their own case. Completing approval creates the employee's effective-dated organisation assignment.</p>
              </div>
            ) : null}
            {selected.decision_reason ? <p className="text-xs text-muted-foreground">Last decision: {selected.decision_reason} · {selected.decided_by}</p> : null}
            {selected.cancellation_reason ? <p className="text-xs text-muted-foreground">Cancellation: {selected.cancellation_reason}</p> : null}
          </section>
        ) : (
          <div className="rounded-lg border p-6 text-sm text-muted-foreground">Select an onboarding case or create one to get started.</div>
        )}
      </div>
    </div>
  );
}
