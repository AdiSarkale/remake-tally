import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Download, Pencil, Save, Trash2, Upload } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { api, BASE_URL, getToken } from "@/lib/api/client";

type Tab = "salary" | "attendance" | "calendar" | "payroll" | "settings";
type SalaryMode = "working_days" | "calendar_days" | "fixed_days";
type CalendarType = "working_day" | "holiday" | "week_off";
type AttendanceStatus = "present" | "absent" | "half_day" | "paid_leave" | "unpaid_leave" | "paid_half_day" | "unpaid_half_day" | "unmarked";
interface SalaryRow {
  employee_id: string; employee_code: string; employee_name: string; department: string; active: boolean; configured: boolean;
  annual_salary: number; basic_pct: number; hra_pct: number; da_pct: number; conveyance_monthly: number; medical_allowance_monthly: number;
  pf_pct: number; professional_tax_monthly: number; tds_monthly: number; monthly_gross: number; basic: number; hra: number; da: number;
  conveyance: number; medical_allowance: number; special_allowance: number; employee_pf: number; professional_tax: number; tds: number;
}
interface SalaryInput {
  annual_salary: number; basic_pct: number; hra_pct: number; da_pct: number; conveyance_monthly: number;
  medical_allowance_monthly: number; pf_pct: number; professional_tax_monthly: number; tds_monthly: number;
}
interface PayrollSettings { id: number; salary_count_mode: SalaryMode; monthly_salary_days: number; week_off_days: number[]; timezone: string; updated_at?: string | null; }
interface CalendarDay { work_date: string; day_type: CalendarType; description: string; is_override: boolean; }
interface AttendanceRow {
  id: string | null; employee_id: string; employee_code: string; employee_name: string; work_date: string; status: string;
  calendar_type: CalendarType; calendar_description: string; punch_in: string | null; punch_out: string | null; overtime_minutes: number; note: string;
}
interface PayrollItem {
  employee_id: string; employee_code: string; employee_name: string; department: string; configured: boolean; annual_salary: number;
  monthly_gross: number; basic: number; hra: number; da: number; conveyance: number; medical_allowance: number; special_allowance: number;
  employee_pf: number; professional_tax: number; tds: number; absence_deduction: number; overtime_pay: number; net_pay: number;
  present_days: number; half_days: number; absent_days: number; paid_leave_days: number; unpaid_leave_days: number; overtime_minutes: number;
}
interface PayrollPreview { year: number; month: number; salary_count_mode: SalaryMode; salary_count_days: number; items: PayrollItem[]; }
interface PayrollRun { id: string; year: number; month: number; status: string; revision: number; created_by: string; created_at: string; finalized_at: string | null; approved_by?: string | null; approved_at?: string | null; locked_at?: string | null; reversed_at?: string | null; reversal_reason?: string; superseded_by?: string | null; superseded_at?: string | null; superseded_reason?: string; employee_count: number; net_total: number; }
interface PayrollException { id: string; employee_id: string | null; work_date: string | null; code: string; severity: "blocking" | "warning"; status: string; detail: string; source_reference: string; }
interface PayrollDailySnapshot { id: string; employee_id: string; work_date: string; input_fingerprint: string; snapshot: Record<string, unknown>; created_at: string; }
const emptySalary: SalaryInput = {
  annual_salary: 0, basic_pct: 50, hra_pct: 40, da_pct: 0, conveyance_monthly: 0,
  medical_allowance_monthly: 0, pf_pct: 12, professional_tax_monthly: 200, tds_monthly: 0,
};
const weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const fallbackTimeZones = ["Asia/Kolkata", "UTC", "Asia/Dubai", "Asia/Singapore", "Asia/Tokyo", "Europe/London", "Europe/Berlin", "America/New_York", "America/Los_Angeles", "Australia/Sydney"];
const timeZoneApi = Intl as unknown as { supportedValuesOf?: (key: "timeZone") => string[] };
const availableTimeZones: string[] = Array.from(new Set(["UTC", ...(timeZoneApi.supportedValuesOf ? timeZoneApi.supportedValuesOf("timeZone") : fallbackTimeZones)]));
const money = (value: number) => new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 2 }).format(value || 0);
const monthName = (year: number, month: number) => new Date(year, month - 1, 1).toLocaleDateString("en-IN", { month: "long", year: "numeric" });
const dayLabel = (value: string) => new Date(value + "T12:00:00").toLocaleDateString("en-IN", { weekday: "short", day: "2-digit", month: "short" });

export function PayrollPanel({ canEdit, username }: { canEdit: boolean; username: string }) {
  const today = new Date();
  const [tab, setTab] = useState<Tab>("salary");
  const [year, setYear] = useState(today.getFullYear());
  const [month, setMonth] = useState(today.getMonth() + 1);
  const [employees, setEmployees] = useState<SalaryRow[]>([]);
  const [settings, setSettings] = useState<PayrollSettings | null>(null);
  const [calendar, setCalendar] = useState<CalendarDay[]>([]);
  const [attendance, setAttendance] = useState<AttendanceRow[]>([]);
  const [attendanceFile, setAttendanceFile] = useState<File | null>(null);
  const [importTimezone, setImportTimezone] = useState("Asia/Kolkata");
  const [selectedEmployee, setSelectedEmployee] = useState("");
  const [editingEmployee, setEditingEmployee] = useState<string | null>(null);
  const [salaryForm, setSalaryForm] = useState<SalaryInput>(emptySalary);
  const [preview, setPreview] = useState<PayrollPreview | null>(null);
  const [runs, setRuns] = useState<PayrollRun[]>([]);
  const [exceptions, setExceptions] = useState<PayrollException[]>([]);
  const [dailySnapshots, setDailySnapshots] = useState<PayrollDailySnapshot[]>([]);
  const [showDailySnapshots, setShowDailySnapshots] = useState(false);
  const [snapshotEmployeeId, setSnapshotEmployeeId] = useState("");
  const [snapshotFilterInitialized, setSnapshotFilterInitialized] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const fail = (err: unknown) => {
    const message = err instanceof Error ? err.message : "Payroll operation failed";
    setError(message); toast.error(message);
  };
  const loadEmployees = useCallback(async () => {
    try {
      const rows = await api.get<SalaryRow[]>("/hr/salaries");
      setEmployees(rows);
      setSelectedEmployee((selected) => selected && rows.some((row) => row.employee_id === selected) ? selected : rows[0]?.employee_id ?? "");
    } catch (err) { fail(err); }
  }, []);
  const loadSettings = useCallback(async () => {
    try { const row = await api.get<PayrollSettings>("/hr/payroll/settings"); setSettings(row); setImportTimezone(row.timezone || "Asia/Kolkata"); } catch (err) { fail(err); }
  }, []);
  const loadCalendar = useCallback(async () => {
    try { setCalendar(await api.get<CalendarDay[]>("/hr/calendar?year=" + year + "&month=" + month)); } catch (err) { fail(err); }
  }, [year, month]);
  const loadAttendance = useCallback(async () => {
    if (!selectedEmployee) { setAttendance([]); return; }
    try {
      setAttendance(await api.get<AttendanceRow[]>("/hr/attendance/monthly?employee_id=" + encodeURIComponent(selectedEmployee) + "&year=" + year + "&month=" + month));
    } catch (err) { fail(err); }
  }, [selectedEmployee, year, month]);
  const loadPreview = useCallback(async () => {
    try { setPreview(await api.get<PayrollPreview>("/hr/payroll/preview?year=" + year + "&month=" + month)); } catch (err) { fail(err); }
  }, [year, month]);
  const loadRuns = useCallback(async () => {
    try { setRuns(await api.get<PayrollRun[]>("/hr/payroll/runs")); } catch (err) { fail(err); }
  }, []);
  useEffect(() => { void loadEmployees(); void loadSettings(); }, [loadEmployees, loadSettings]);
  useEffect(() => {
    if (tab === "calendar") void loadCalendar();
    if (tab === "attendance") void loadAttendance();
    if (tab === "payroll") { void loadPreview(); void loadRuns(); }
  }, [tab, loadCalendar, loadAttendance, loadPreview, loadRuns]);

  const editSalary = (row: SalaryRow) => {
    setEditingEmployee(row.employee_id);
    setSalaryForm({
      annual_salary: row.annual_salary, basic_pct: row.basic_pct, hra_pct: row.hra_pct, da_pct: row.da_pct,
      conveyance_monthly: row.conveyance_monthly, medical_allowance_monthly: row.medical_allowance_monthly,
      pf_pct: row.pf_pct, professional_tax_monthly: row.professional_tax_monthly, tds_monthly: row.tds_monthly,
    });
  };
  const saveSalary = async () => {
    if (!editingEmployee) return;
    setBusy(true);
    try {
      await api.put("/hr/employees/" + editingEmployee + "/salary", salaryForm);
      toast.success("Salary structure saved"); setEditingEmployee(null); await loadEmployees();
    } catch (err) { fail(err); } finally { setBusy(false); }
  };
  const saveSettings = async () => {
    if (!settings) return;
    setBusy(true);
    try { setSettings(await api.put<PayrollSettings>("/hr/payroll/settings", settings)); toast.success("Payroll settings saved"); await loadCalendar(); }
    catch (err) { fail(err); } finally { setBusy(false); }
  };
  const saveCalendarDay = async (day: CalendarDay) => {
    setBusy(true);
    try {
      await api.put("/hr/calendar/" + day.work_date, { day_type: day.day_type, description: day.description });
      toast.success("Calendar updated for " + day.work_date); await loadCalendar();
    } catch (err) { fail(err); } finally { setBusy(false); }
  };
  const resetCalendarDay = async (day: CalendarDay) => {
    setBusy(true);
    try { await api.delete("/hr/calendar/" + day.work_date); toast.success("Calendar override removed"); await loadCalendar(); }
    catch (err) { fail(err); } finally { setBusy(false); }
  };
  const saveAttendance = async (row: AttendanceRow) => {
    setBusy(true);
    try {
      await api.put("/hr/attendance", {
        employee_id: row.employee_id, work_date: row.work_date, status: row.status as AttendanceStatus,
        punch_in: row.punch_in || null, punch_out: row.punch_out || null,
        overtime_minutes: Number(row.overtime_minutes) || 0, note: row.note || "",
      });
      toast.success("Attendance saved for " + row.work_date); await loadAttendance();
    } catch (err) { fail(err); } finally { setBusy(false); }
  };

  const downloadAttendanceTemplate = async () => {
    setBusy(true);
    try {
      const token = getToken();
      const response = await fetch(
        BASE_URL + "/api/v1/hr/attendance/template?year=" + year + "&month=" + month,
        { headers: token ? { Authorization: "Bearer " + token } : {} },
      );
      if (!response.ok) {
        let detail = "Attendance template download failed";
        try { const body = await response.json() as { detail?: string }; detail = body.detail ?? detail; } catch { /* API may return a non-JSON error */ }
        throw new Error(detail);
      }
      const objectUrl = URL.createObjectURL(await response.blob());
      const anchor = document.createElement("a");
      anchor.href = objectUrl;
      anchor.download = "minitally-attendance-template-" + year + "-" + String(month).padStart(2, "0") + ".xlsx";
      document.body.appendChild(anchor); anchor.click(); anchor.remove(); window.setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);
      toast.success("Attendance template downloaded");
    } catch (err) { fail(err); } finally { setBusy(false); }
  };
  const importAttendanceWorkbook = async () => {
    if (!attendanceFile) {
      toast.error("Choose an .xlsx attendance workbook first");
      return;
    }
    setBusy(true);
    try {
      const token = getToken();
      const formData = new FormData();
      formData.append("file", attendanceFile);
      const response = await fetch(
        BASE_URL + "/api/v1/hr/attendance/import?year=" + year + "&month=" + month + "&import_timezone=" + encodeURIComponent(importTimezone),
        { method: "POST", headers: token ? { Authorization: "Bearer " + token } : {}, body: formData },
      );
      if (!response.ok) {
        let detail = "Attendance import failed";
        try {
          const body = await response.json() as { detail?: string | Array<{ msg?: string }> };
          if (typeof body.detail === "string") detail = body.detail;
          else if (Array.isArray(body.detail)) detail = body.detail.map((item) => item.msg ?? "Invalid attendance workbook").join(", ");
        } catch { /* API may return a non-JSON error */ }
        throw new Error(detail);
      }
      const result = await response.json() as { rows_processed: number; created: number; updated: number; cleared: number };
      toast.success("Attendance import complete: " + result.created + " added, " + result.updated + " updated, " + result.cleared + " cleared (" + result.rows_processed + " rows).");
      setAttendanceFile(null);
      await Promise.all([loadAttendance(), loadPreview()]);
    } catch (err) { fail(err); } finally { setBusy(false); }
  };

  const selectedRun = runs
    .filter((run) => run.year === year && run.month === month)
    .sort((a, b) => b.revision - a.revision)[0];
  useEffect(() => {
    if (tab !== "payroll" || !selectedRun) {
      setExceptions([]);
      setDailySnapshots([]);
      setShowDailySnapshots(false);
      return;
    }
    setDailySnapshots([]);
    setShowDailySnapshots(false);
    void api.get<PayrollException[]>("/hr/payroll/revisions/" + selectedRun.id + "/exceptions")
      .then(setExceptions).catch(fail);
  }, [tab, selectedRun?.id]);

  const refreshPayroll = async () => Promise.all([loadPreview(), loadRuns()]);

  const preparePayroll = async () => {
    setBusy(true);
    try {
      const run = await api.post<PayrollRun>("/hr/payroll/runs/" + year + "/" + month + "/prepare");
      toast.success("Payroll snapshot prepared — revision " + run.revision);
      await refreshPayroll();
    } catch (err) { fail(err); } finally { setBusy(false); }
  };
  const supersedePayroll = async () => {
    if (!selectedRun) return;
    const reason = window.prompt("Reason for superseding this payroll revision (minimum 10 characters):");
    if (!reason?.trim() || reason.trim().length < 10) return;
    setBusy(true);
    try {
      await api.post("/hr/payroll/runs/" + selectedRun.id + "/supersede", { reason });
      toast.success("Payroll revision superseded; the original snapshot remains in history.");
      await refreshPayroll();
    } catch (err) { fail(err); } finally { setBusy(false); }
  };
  useEffect(() => {
    if (!snapshotFilterInitialized && selectedEmployee) {
      setSnapshotEmployeeId(selectedEmployee);
      setSnapshotFilterInitialized(true);
    }
  }, [snapshotFilterInitialized, selectedEmployee]);

  const loadDailySnapshots = async () => {
    if (!selectedRun) return;
    setBusy(true);
    try {
      const query = snapshotEmployeeId ? "?employee_id=" + encodeURIComponent(snapshotEmployeeId) : "";
      setDailySnapshots(await api.get<PayrollDailySnapshot[]>("/hr/payroll/revisions/" + selectedRun.id + "/daily-snapshots" + query));
      setShowDailySnapshots(true);
    } catch (err) { fail(err); } finally { setBusy(false); }
  };
  const approvePayroll = async () => {
    if (!selectedRun) return;
    setBusy(true);
    try {
      await api.post("/hr/payroll/runs/" + selectedRun.id + "/approve");
      toast.success("Payroll approved"); await refreshPayroll();
    } catch (err) { fail(err); } finally { setBusy(false); }
  };
  const finalizePayroll = async () => {
    setBusy(true);
    try {
      await api.post("/hr/payroll/runs/" + year + "/" + month + "/finalize");
      toast.success("Payroll finalized for " + monthName(year, month)); await refreshPayroll();
    } catch (err) { fail(err); } finally { setBusy(false); }
  };
  const lockPayroll = async () => {
    if (!selectedRun) return;
    setBusy(true);
    try {
      await api.post("/hr/payroll/runs/" + selectedRun.id + "/lock");
      toast.success("Payroll locked"); await refreshPayroll();
    } catch (err) { fail(err); } finally { setBusy(false); }
  };
  const reversePayroll = async () => {
    if (!selectedRun) return;
    const reason = window.prompt("Enter the reason for reversing this payroll (minimum 10 characters):");
    if (!reason?.trim() || reason.trim().length < 10) { if (reason !== null) toast.error("Reversal reason must be at least 10 characters"); return; }
    setBusy(true);
    try {
      await api.post("/hr/payroll/runs/" + selectedRun.id + "/reverse", { reason });
      toast.success("Payroll revision reversed; the original snapshot remains in history");
      await refreshPayroll();
    } catch (err) { fail(err); } finally { setBusy(false); }
  };
  const downloadSlip = async (employeeId: string, code: string) => {
    setBusy(true);
    try {
      const token = getToken();
      const response = await fetch(BASE_URL + "/api/v1/hr/payroll/slips/" + encodeURIComponent(employeeId) + "/" + year + "/" + month, {
        headers: token ? { Authorization: "Bearer " + token } : {},
      });
      if (!response.ok) {
        let detail = "Salary slip download failed";
        try { const body = await response.json() as { detail?: string }; detail = body.detail ?? detail; } catch { /* API may return a non-JSON error */ }
        throw new Error(detail);
      }
      const objectUrl = URL.createObjectURL(await response.blob());
      const anchor = document.createElement("a");
      anchor.href = objectUrl; anchor.download = "salary-slip-" + code + "-" + year + "-" + String(month).padStart(2, "0") + ".pdf";
      document.body.appendChild(anchor); anchor.click(); anchor.remove(); URL.revokeObjectURL(objectUrl);
    } catch (err) { fail(err); } finally { setBusy(false); }
  };
  const patchAttendance = (dateValue: string, patch: Partial<AttendanceRow>) => setAttendance((rows) => rows.map((row) => row.work_date === dateValue ? { ...row, ...patch } : row));
  const patchCalendar = (dateValue: string, patch: Partial<CalendarDay>) => setCalendar((rows) => rows.map((row) => row.work_date === dateValue ? { ...row, ...patch } : row));
  const periods = <div className="flex flex-wrap items-center gap-2">
    <label className="text-xs text-muted-foreground" htmlFor="payroll-month">Month</label>
    <select id="payroll-month" className="h-9 rounded-md border bg-background px-3 text-sm" value={month} onChange={(e) => setMonth(Number(e.target.value))}>
      {Array.from({ length: 12 }, (_, i) => <option key={i + 1} value={i + 1}>{new Date(2026, i, 1).toLocaleDateString("en-IN", { month: "long" })}</option>)}
    </select>
    <label className="text-xs text-muted-foreground" htmlFor="payroll-year">Year</label>
    <Input id="payroll-year" className="w-24" type="number" value={year} onChange={(e) => setYear(Math.max(2000, Math.min(2100, Number(e.target.value) || today.getFullYear())))} />
    <span className="text-xs text-muted-foreground">{monthName(year, month)}</span>
  </div>;

  return <section className="space-y-4">
    <header className="flex flex-wrap items-start justify-between gap-3">
      <div><h2 className="text-lg font-semibold">Payroll & Attendance</h2><p className="text-sm text-muted-foreground">Salary profiles, working calendar, daily attendance, and finalized salary slips.</p></div>
      {periods}
    </header>
    <div className="flex flex-wrap gap-2 border-b pb-3" role="tablist" aria-label="Payroll tools">
      <Button size="sm" variant={tab === "salary" ? "default" : "outline"} onClick={() => setTab("salary")}>Salary Structure</Button>
      <Button size="sm" variant={tab === "attendance" ? "default" : "outline"} onClick={() => setTab("attendance")}>Daily Attendance</Button>
      <Button size="sm" variant={tab === "calendar" ? "default" : "outline"} onClick={() => setTab("calendar")}>Calendar & Holidays</Button>
      <Button size="sm" variant={tab === "payroll" ? "default" : "outline"} onClick={() => setTab("payroll")}>Monthly Payroll</Button>
      <Button size="sm" variant={tab === "settings" ? "default" : "outline"} onClick={() => setTab("settings")}>Payroll Settings</Button>
    </div>
    {error ? <div className="rounded-md border border-destructive/40 px-3 py-2 text-sm text-destructive" role="alert">{error}<button className="ml-2 underline" onClick={() => setError("")}>Dismiss</button></div> : null}

    {tab === "salary" ? <div className="space-y-4">
      <p className="text-sm text-muted-foreground">Monthly gross equals annual salary ÷ 12. Special allowance balances gross after the configured components.</p>
      {editingEmployee ? <div className="space-y-3 rounded-lg border p-4">
        <div className="flex items-center justify-between"><h3 className="font-semibold">Edit salary — {employees.find((row) => row.employee_id === editingEmployee)?.employee_name}</h3><Button size="sm" variant="outline" onClick={() => setEditingEmployee(null)}>Cancel</Button></div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {([
            ["annual_salary", "Annual salary (₹)"], ["basic_pct", "Basic (% of gross)"], ["hra_pct", "HRA (% of basic)"], ["da_pct", "DA (% of gross)"],
            ["conveyance_monthly", "Conveyance / month (₹)"], ["medical_allowance_monthly", "Medical allowance / month (₹)"],
            ["pf_pct", "Employee PF (% of basic)"], ["professional_tax_monthly", "Professional tax / month (₹)"], ["tds_monthly", "TDS / month (₹)"],
          ] as const).map(([field, label]) => <label key={field} className="space-y-1 text-sm"><span>{label}</span><Input disabled={!canEdit || busy} type="number" min="0" step="0.01" value={salaryForm[field]} onChange={(e) => setSalaryForm((old) => ({ ...old, [field]: Number(e.target.value) }))} /></label>)}
        </div>
        <p className="text-xs text-muted-foreground">Basic + HRA + DA + fixed allowances must not exceed monthly gross.</p>
        <p role="note" className="rounded-md border border-amber-500/40 bg-amber-500/5 p-3 text-xs text-amber-900 dark:text-amber-200">PF, Professional Tax (PT) and TDS are configured/manual deductions in this release. They are not certified statutory calculations. Verify the applicable jurisdiction, employee eligibility, effective-date rules and current rates with a qualified payroll professional before finalizing live payroll.</p>
        {canEdit ? <Button disabled={busy || salaryForm.annual_salary <= 0} onClick={() => void saveSalary()}><Save className="mr-1 size-4" />Save salary structure</Button> : null}
        <div className="grid gap-2 rounded-md bg-muted/40 p-3 text-sm sm:grid-cols-3">
          <div>Monthly gross <strong>{money(salaryForm.annual_salary / 12)}</strong></div>
          <div>Basic <strong>{money(salaryForm.annual_salary / 12 * salaryForm.basic_pct / 100)}</strong></div>
          <div>HRA <strong>{money(salaryForm.annual_salary / 12 * salaryForm.basic_pct / 100 * salaryForm.hra_pct / 100)}</strong></div>
          <div>DA <strong>{money(salaryForm.annual_salary / 12 * salaryForm.da_pct / 100)}</strong></div>
          <div>PF <strong>{money(salaryForm.annual_salary / 12 * salaryForm.basic_pct / 100 * salaryForm.pf_pct / 100)}</strong></div>
        </div>
      </div> : null}
      <div className="overflow-x-auto rounded-lg border"><table className="w-full min-w-[980px] text-sm">
        <thead className="bg-muted/50 text-left"><tr>{["Employee", "Department", "Annual salary", "Monthly gross", "Basic", "HRA", "Special allowance", "PF / PT / TDS", ""].map((title) => <th key={title} className="px-3 py-2 font-medium">{title}</th>)}</tr></thead>
        <tbody>{employees.map((row) => <tr key={row.employee_id} className="border-t">
          <td className="px-3 py-2"><div className="font-medium">{row.employee_name}</div><div className="text-xs text-muted-foreground">{row.employee_code}{row.active ? "" : " · Inactive"}</div></td>
          <td className="px-3 py-2">{row.department || "—"}</td><td className="px-3 py-2 tabular-nums">{row.configured ? money(row.annual_salary) : "Not configured"}</td>
          <td className="px-3 py-2 tabular-nums">{money(row.monthly_gross)}</td><td className="px-3 py-2 tabular-nums">{money(row.basic)}</td><td className="px-3 py-2 tabular-nums">{money(row.hra)}</td>
          <td className="px-3 py-2 tabular-nums">{money(row.special_allowance)}</td><td className="px-3 py-2 tabular-nums">{money(row.employee_pf + row.professional_tax + row.tds)}</td>
          <td className="px-3 py-2">{canEdit ? <Button size="sm" variant="outline" onClick={() => editSalary(row)}><Pencil className="mr-1 size-3.5" />{row.configured ? "Edit" : "Set salary"}</Button> : null}</td>
        </tr>)}{employees.length === 0 ? <tr><td colSpan={9} className="px-3 py-8 text-center text-muted-foreground">No employees found.</td></tr> : null}</tbody>
      </table></div>
    </div> : null}

    {tab === "calendar" ? <div className="space-y-3">
      <p className="text-sm text-muted-foreground">Edit individual holidays and week-offs here. Remove an override to restore the default rule from Payroll Settings.</p>
      <div className="overflow-x-auto rounded-lg border"><table className="w-full min-w-[700px] text-sm"><thead className="bg-muted/50 text-left"><tr>{["Date", "Default / current", "Calendar classification", "Description", "Actions"].map((title) => <th key={title} className="px-3 py-2 font-medium">{title}</th>)}</tr></thead>
        <tbody>{calendar.map((day) => <tr key={day.work_date} className="border-t"><td className="px-3 py-2">{dayLabel(day.work_date)}</td><td className="px-3 py-2">{day.is_override ? "Override" : "Default"}</td>
          <td className="px-3 py-2"><select aria-label={"Classification " + day.work_date} disabled={!canEdit || busy} className="h-8 rounded-md border bg-background px-2" value={day.day_type} onChange={(e) => patchCalendar(day.work_date, { day_type: e.target.value as CalendarType })}><option value="working_day">Working day</option><option value="holiday">Holiday</option><option value="week_off">Week-off</option></select></td>
          <td className="px-3 py-2"><Input aria-label={"Description " + day.work_date} disabled={!canEdit || busy} value={day.description} placeholder="Optional note" onChange={(e) => patchCalendar(day.work_date, { description: e.target.value })} /></td>
          <td className="px-3 py-2"><div className="flex gap-1">{canEdit ? <Button size="sm" disabled={busy} onClick={() => void saveCalendarDay(day)}><Save className="mr-1 size-3.5" />Save</Button> : null}{canEdit && day.is_override ? <Button size="icon" variant="outline" aria-label="Remove calendar override" disabled={busy} onClick={() => void resetCalendarDay(day)}><Trash2 className="size-4" /></Button> : null}</div></td>
        </tr>)}</tbody></table></div>
    </div> : null}

    {tab === "attendance" ? <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-3"><label className="text-sm font-medium" htmlFor="attendance-employee">Employee</label><select id="attendance-employee" className="h-9 min-w-[240px] rounded-md border bg-background px-3 text-sm" value={selectedEmployee} onChange={(e) => setSelectedEmployee(e.target.value)}>{employees.map((row) => <option key={row.employee_id} value={row.employee_id}>{row.employee_code} — {row.employee_name}</option>)}</select><Button size="sm" variant="outline" disabled={busy} onClick={() => void loadAttendance()}>Refresh month</Button></div>
      <div className="flex flex-wrap items-center gap-3 rounded-lg border p-3">
        <div className="min-w-0 flex-1"><h3 className="font-medium">Bulk attendance import</h3><p className="text-xs text-muted-foreground">Download the template for {monthName(year, month)}. Select the timezone in which the Excel punch times were recorded. The import validates the entire workbook and changes no rows if any validation error is found.</p></div>
        <Button size="sm" variant="outline" disabled={busy} onClick={() => void downloadAttendanceTemplate()}><Download className="mr-1 size-3.5" />Download Excel template</Button>
        {canEdit ? <>
          <label className="min-w-[220px] space-y-1 text-xs"><span className="block font-medium">Timezone used by this Excel file</span><select aria-label="Attendance import timezone" className="h-9 w-full rounded-md border bg-background px-2 text-sm" disabled={busy} value={importTimezone} onChange={(event) => setImportTimezone(event.target.value)}>{!availableTimeZones.includes(importTimezone) ? <option value={importTimezone}>{importTimezone}</option> : null}{availableTimeZones.map((zone) => <option key={zone} value={zone}>{zone}</option>)}</select></label>
          <label className="text-sm"><span className="sr-only">Choose attendance workbook</span><input key={attendanceFile ? attendanceFile.name + ":" + attendanceFile.size : "attendance-empty"} type="file" accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" disabled={busy} className="max-w-[260px] text-sm file:mr-2 file:rounded-md file:border file:bg-background file:px-2 file:py-1" onChange={(event) => setAttendanceFile(event.target.files?.[0] ?? null)} /></label>
          <Button size="sm" disabled={busy || !attendanceFile} onClick={() => void importAttendanceWorkbook()}><Upload className="mr-1 size-3.5" />Import attendance</Button>
        </> : null}
      </div>
      <p className="text-sm text-muted-foreground">The fixed format is: Employee Code, Work Date, Status, Overtime Minutes, Punch In, Punch Out, Note. Use one row per employee per date; the Work Date must be within the selected month. Accepted statuses are present, half_day, absent, paid_leave, unpaid_leave, paid_half_day, unpaid_half_day, and unmarked (clears that date).</p>
      <p className="text-sm text-muted-foreground">Attendance is tracked for each calendar day of the selected month. A holiday/week-off may still be marked present when worked.</p>
      <div className="overflow-x-auto rounded-lg border"><table className="w-full min-w-[900px] text-sm"><thead className="bg-muted/50 text-left"><tr>{["Date", "Calendar", "Attendance", "OT minutes", "Note", "Action"].map((title) => <th key={title} className="px-3 py-2 font-medium">{title}</th>)}</tr></thead>
        <tbody>{attendance.map((row) => <tr key={row.work_date} className="border-t"><td className="px-3 py-2">{dayLabel(row.work_date)}</td>
          <td className="px-3 py-2">{row.calendar_type.replace("_", " ")}{row.calendar_description ? <div className="text-xs text-muted-foreground">{row.calendar_description}</div> : null}</td>
          <td className="px-3 py-2"><select disabled={!canEdit || busy} aria-label={"Attendance " + row.work_date} className="h-8 rounded-md border bg-background px-2" value={(["present", "absent", "half_day", "paid_leave", "unpaid_leave", "paid_half_day", "unpaid_half_day", "unmarked"] as string[]).includes(row.status) ? row.status : "unmarked"} onChange={(e) => patchAttendance(row.work_date, { status: e.target.value })}>{[["present", "Present"], ["absent", "Absent"], ["half_day", "Half day (unpaid)"], ["paid_half_day", "Paid half day"], ["unpaid_half_day", "Unpaid half day"], ["paid_leave", "Paid leave"], ["unpaid_leave", "Unpaid leave"], ["unmarked", "Unmarked"]].map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></td>
          <td className="px-3 py-2"><Input className="w-24" type="number" min="0" max="1440" disabled={!canEdit || busy} value={row.overtime_minutes} onChange={(e) => patchAttendance(row.work_date, { overtime_minutes: Number(e.target.value) })} /></td>
          <td className="px-3 py-2"><Input className="min-w-[140px]" disabled={!canEdit || busy} value={row.note} onChange={(e) => patchAttendance(row.work_date, { note: e.target.value })} /></td>
          <td className="px-3 py-2">{canEdit ? <Button size="sm" disabled={busy} onClick={() => void saveAttendance(row)}><Save className="mr-1 size-3.5" />Save</Button> : null}</td>
        </tr>)}</tbody></table></div>
    </div> : null}

    {tab === "settings" ? settings ? <div className="max-w-3xl space-y-4 rounded-lg border p-4">
      <div><h3 className="font-semibold">Monthly salary count</h3><p className="text-sm text-muted-foreground">The divisor affects daily absence deductions and overtime calculations.</p></div>
      <label className="block space-y-1 text-sm"><span>Salary count mode</span><select className="h-9 w-full rounded-md border bg-background px-3" disabled={!canEdit || busy} value={settings.salary_count_mode} onChange={(e) => setSettings({ ...settings, salary_count_mode: e.target.value as SalaryMode })}><option value="working_days">Actual working days in month</option><option value="calendar_days">All calendar days in month</option><option value="fixed_days">Fixed monthly days</option></select></label>
      <label className="block max-w-xs space-y-1 text-sm"><span>Fixed monthly salary days (1–31)</span><Input type="number" min="1" max="31" disabled={!canEdit || busy} value={settings.monthly_salary_days} onChange={(e) => setSettings({ ...settings, monthly_salary_days: Math.max(1, Math.min(31, Number(e.target.value) || 1)) })} /></label>
      <fieldset className="space-y-2"><legend className="text-sm font-medium">Default week-offs</legend><div className="grid grid-cols-2 gap-2 sm:grid-cols-4">{weekdays.map((label, index) => <label key={label} className="flex items-center gap-2 rounded-md border p-2 text-sm"><input type="checkbox" disabled={!canEdit || busy} checked={settings.week_off_days.includes(index)} onChange={(e) => setSettings({ ...settings, week_off_days: e.target.checked ? [...settings.week_off_days, index].sort() : settings.week_off_days.filter((day) => day !== index) })} />{label}</label>)}</div></fieldset>
      <p className="text-xs text-muted-foreground">A calendar override takes precedence over the default week-offs.</p>
      {canEdit ? <Button disabled={busy} onClick={() => void saveSettings()}><Save className="mr-1 size-4" />Save payroll settings</Button> : null}
    </div> : <p className="text-sm text-muted-foreground">Loading payroll settings…</p> : null}

    {tab === "payroll" ? <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border p-3">
        <div>
          <h3 className="font-semibold">Payroll preview — {monthName(year, month)}</h3>
          <p className="text-sm text-muted-foreground">Divisor: {preview?.salary_count_days ?? "—"} days ({preview?.salary_count_mode.replace("_", " ") ?? "loading"}).</p>
          <p className="mt-1 text-xs text-muted-foreground">
            {selectedRun ? "Revision " + selectedRun.revision + " · " + selectedRun.status + (selectedRun.approved_by ? " · Approved by " + selectedRun.approved_by : "") : "No payroll snapshot prepared for this period."}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" disabled={busy} onClick={() => void refreshPayroll()}>Refresh</Button>
          {canEdit && (!selectedRun || selectedRun.status === "reversed" || selectedRun.status === "superseded") ? <Button disabled={busy || !preview?.items.some((item) => item.configured)} onClick={() => void preparePayroll()}>Prepare snapshot</Button> : null}
          {canEdit && (selectedRun?.status === "prepared" || selectedRun?.status === "approved") ? <Button variant="outline" disabled={busy} onClick={() => void supersedePayroll()}>Supersede revision</Button> : null}
          {canEdit && selectedRun?.status === "prepared" && selectedRun.created_by !== username ? <Button disabled={busy} onClick={() => void approvePayroll()}>Approve</Button> : null}
          {canEdit && selectedRun?.status === "prepared" && selectedRun.created_by === username ? <span className="self-center text-xs text-muted-foreground">Awaiting a different approver</span> : null}
          {canEdit && selectedRun?.status === "approved" ? <Button disabled={busy} onClick={() => void finalizePayroll()}>Finalize</Button> : null}
          {canEdit && selectedRun?.status === "finalized" ? <Button disabled={busy} onClick={() => void lockPayroll()}>Lock payroll</Button> : null}
          {canEdit && (selectedRun?.status === "finalized" || selectedRun?.status === "locked") ? <Button variant="destructive" disabled={busy} onClick={() => void reversePayroll()}>Reverse</Button> : null}
        </div>
      </div>
      {selectedRun ? <div className="flex flex-wrap items-end gap-2">
        <label className="min-w-[220px] space-y-1 text-xs"><span className="block font-medium">Daily snapshot employee</span><select className="h-9 w-full rounded-md border bg-background px-2 text-sm" value={snapshotEmployeeId} onChange={(event) => setSnapshotEmployeeId(event.target.value)}><option value="">All employees (large result)</option>{employees.map((employee) => <option key={employee.employee_id} value={employee.employee_id}>{employee.employee_code} · {employee.employee_name}</option>)}</select></label>
        <Button size="sm" variant="outline" disabled={busy} onClick={() => void loadDailySnapshots()}>View daily source snapshots</Button>
        <span className="self-center text-xs text-muted-foreground">{exceptions.filter((row) => row.status === "open" && row.severity === "blocking").length} blocking exception(s)</span>
      </div> : null}
      {exceptions.length ? <div className="space-y-2 rounded-lg border p-3">
        <h3 className="font-semibold">Payroll exceptions</h3>
        <div className="space-y-2">{exceptions.map((row) => <div key={row.id} className="rounded-md border p-3 text-sm">
          <div className="flex flex-wrap items-center gap-2"><span className="font-medium">{row.code}</span><span className={row.severity === "blocking" ? "text-destructive font-medium" : "text-muted-foreground"}>{row.severity}</span><span className="text-muted-foreground">{row.status}</span><span>{row.work_date ?? "Period-level"}</span></div>
          <p className="mt-1">{row.detail}</p>{row.source_reference ? <p className="mt-1 text-xs text-muted-foreground">Source: {row.source_reference}</p> : null}
        </div>)}</div>
      </div> : null}
      {showDailySnapshots ? <div className="space-y-2 rounded-lg border p-3">
        <div className="flex items-center justify-between"><h3 className="font-semibold">Immutable daily source snapshots</h3><Button size="sm" variant="outline" onClick={() => setShowDailySnapshots(false)}>Hide</Button></div>
        <div className="overflow-x-auto"><table className="w-full min-w-[850px] text-sm"><thead className="bg-muted/50 text-left"><tr>{["Employee ID","Work date","Day type","Roster","Attendance","Approved OT","Source anomalies","Fingerprint"].map(h=><th key={h} className="px-2 py-2">{h}</th>)}</tr></thead>
        <tbody>{dailySnapshots.map(row=>{
          const s=row.snapshot as {day_type?:string;roster?:{status?:string;shift_code?:string};attendance?:{status?:string};approved_payable_overtime_minutes?:number;source_anomalies?:unknown[]};
          return <tr key={row.id} className="border-t"><td className="px-2 py-2">{row.employee_id}</td><td className="px-2 py-2">{row.work_date}</td><td className="px-2 py-2">{s.day_type ?? "—"}</td><td className="px-2 py-2">{s.roster?.status ? s.roster.status + (s.roster.shift_code ? " · "+s.roster.shift_code : "") : "—"}</td><td className="px-2 py-2">{s.attendance?.status ?? "—"}</td><td className="px-2 py-2">{s.approved_payable_overtime_minutes ?? 0} min</td><td className="px-2 py-2">{s.source_anomalies?.length ?? 0}</td><td className="px-2 py-2"><details><summary className="cursor-pointer text-xs">Inspect</summary><pre className="mt-2 max-w-xl overflow-auto whitespace-pre-wrap text-xs">{JSON.stringify(row.snapshot,null,2)}</pre><p className="mt-1 text-xs text-muted-foreground">{row.input_fingerprint}</p></details></td></tr>
        })}{dailySnapshots.length===0?<tr><td colSpan={8} className="px-3 py-4 text-center text-muted-foreground">No daily snapshots found.</td></tr>:null}</tbody></table></div>
      </div> : null}
      <div className="overflow-x-auto rounded-lg border"><table className="w-full min-w-[1050px] text-sm"><thead className="bg-muted/50 text-left"><tr>{["Employee", "Annual salary", "Gross/month", "Absent", "Half days", "Unpaid leave", "Total deductions", "Overtime pay", "Net payable", "Slip"].map((title) => <th key={title} className="px-3 py-2 font-medium">{title}</th>)}</tr></thead>
        <tbody>{(preview?.items ?? []).map((item) => <tr key={item.employee_id} className="border-t"><td className="px-3 py-2"><div>{item.employee_name}</div><div className="text-xs text-muted-foreground">{item.employee_code}{item.configured ? "" : " · Salary missing"}</div></td>
          <td className="px-3 py-2 tabular-nums">{money(item.annual_salary)}</td><td className="px-3 py-2 tabular-nums">{money(item.monthly_gross)}</td><td className="px-3 py-2">{item.absent_days}</td><td className="px-3 py-2">{item.half_days}</td><td className="px-3 py-2">{item.unpaid_leave_days}</td>
          <td className="px-3 py-2 tabular-nums">{money(item.absence_deduction + item.employee_pf + item.professional_tax + item.tds)}</td><td className="px-3 py-2 tabular-nums">{money(item.overtime_pay)}</td><td className="px-3 py-2 font-semibold tabular-nums">{money(item.net_pay)}</td>
          <td className="px-3 py-2">{(selectedRun?.status === "finalized" || selectedRun?.status === "locked") ? <Button size="sm" variant="outline" disabled={busy} onClick={() => void downloadSlip(item.employee_id, item.employee_code)}><Download className="mr-1 size-3.5" />PDF</Button> : "—"}</td>
        </tr>)}{(preview?.items.length ?? 0) === 0 ? <tr><td colSpan={10} className="px-3 py-8 text-center text-muted-foreground">No active employees for this period.</td></tr> : null}</tbody>
      </table></div>
      <div className="space-y-2"><h3 className="font-semibold">Payroll revision history</h3><div className="overflow-x-auto rounded-lg border"><table className="w-full min-w-[600px] text-sm"><thead className="bg-muted/50 text-left"><tr>{["Period / revision", "Employees", "Net total", "Status", "Created by", "Approved by", "Supersession reason"].map((title) => <th key={title} className="px-3 py-2 font-medium">{title}</th>)}</tr></thead>
        <tbody>{runs.map((run) => <tr key={run.id} className="border-t"><td className="px-3 py-2">{monthName(run.year, run.month)} · r{run.revision}</td><td className="px-3 py-2">{run.employee_count}</td><td className="px-3 py-2 tabular-nums">{money(run.net_total)}</td><td className="px-3 py-2 capitalize">{run.status}</td><td className="px-3 py-2">{run.created_by}</td><td className="px-3 py-2">{run.approved_by || "—"}</td><td className="px-3 py-2 text-xs">{run.superseded_reason || "—"}</td></tr>)}{runs.length === 0 ? <tr><td colSpan={7} className="px-3 py-6 text-center text-muted-foreground">No payroll runs yet.</td></tr> : null}</tbody></table></div></div>
    </div> : null}
  </section>;
}
