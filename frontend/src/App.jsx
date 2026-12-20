import { useEffect, useState } from "react";
import axios from "axios";
import {
  startAuthentication,
  startRegistration,
} from "@simplewebauthn/browser";

import {
  LayoutDashboard,
  Users,
  CalendarCheck,
  CalendarDays,
  Clock,
  BarChart3,
  LogOut,
  Menu,
  X,
  UserCircle,
  RefreshCw,
  CheckCircle,
  XCircle,
  Coffee,
  BriefcaseBusiness,
  Plus,
  AlertCircle,
  Eye,
  EyeOff,
  Lock,
  User,
} from "lucide-react";

const API = axios.create({
  baseURL: "https://smart-attendance-calculation-system.onrender.com",
});

API.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// ------------------------------------------------------
// HELPERS + SHARED STYLES
// ------------------------------------------------------

const today = () => new Date().toISOString().slice(0, 10);

const formatDate = (value) => {
  if (!value) return "-";
  return new Date(value).toLocaleDateString("en-GB");
};

const formatTime = (value) => {
  if (!value) return "-";
  return String(value).slice(0, 5);
};

const cardClass = "rounded-2xl border border-slate-200 bg-white p-6 shadow-sm";

const labelClass = "mb-2 block text-sm font-medium text-slate-700";

const inputClass =
  "w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-indigo-500 focus:ring-4 focus:ring-indigo-100";

const primaryBtn =
  "inline-flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:opacity-60";

const outlineBtn =
  "inline-flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-600 transition hover:bg-slate-50";

function PageTitle({ title, description, action }) {
  return (
    <div className="mb-8 flex flex-wrap items-center justify-between gap-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          {title}
        </h1>
        <p className="mt-1.5 text-sm text-slate-500">{description}</p>
      </div>
      {action}
    </div>
  );
}

function Loading() {
  return (
    <div className="flex min-h-40 items-center justify-center text-sm text-slate-500">
      <RefreshCw size={18} className="mr-2 animate-spin" />
      Loading...
    </div>
  );
}

function Alert({ type = "error", children }) {
  const style =
    type === "success"
      ? "border-emerald-200 bg-emerald-50 text-emerald-700"
      : "border-rose-200 bg-rose-50 text-rose-700";

  const Icon = type === "success" ? CheckCircle : AlertCircle;

  return (
    <div
      className={`mb-5 flex items-start gap-3 rounded-xl border px-4 py-3 text-sm ${style}`}
    >
      <Icon size={18} className="mt-0.5 shrink-0" />
      <span>{children}</span>
    </div>
  );
}

function StatCard({ title, value, icon: Icon, color }) {
  return (
    <div className={cardClass}>
      <div className="flex items-center justify-between gap-4">
        <div>
          <p className="text-sm font-medium text-slate-500">{title}</p>
          <h2 className="mt-2 text-3xl font-bold text-slate-900">{value}</h2>
        </div>
        <div className={`shrink-0 rounded-xl p-3 ${color}`}>
          <Icon size={22} />
        </div>
      </div>
    </div>
  );
}

function StatusBadge({ status }) {
  const value = String(status || "Unknown");
  const lower = value.toLowerCase();

  let style = "bg-slate-100 text-slate-600";
  let dot = "bg-slate-400";

  if (["present", "approved", "active"].includes(lower)) {
    style = "bg-emerald-50 text-emerald-700";
    dot = "bg-emerald-500";
  } else if (["late", "pending"].includes(lower)) {
    style = "bg-amber-50 text-amber-700";
    dot = "bg-amber-500";
  } else if (["absent", "rejected", "inactive"].includes(lower)) {
    style = "bg-rose-50 text-rose-700";
    dot = "bg-rose-500";
  }

  return (
    <span
      className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-3 py-1 text-xs font-semibold ${style}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${dot}`} />
      {value}
    </span>
  );
}

function DataTable({ columns, rows, emptyMessage = "No records found." }) {
  return (
    <div className="overflow-x-auto rounded-xl border border-slate-200">
      <table className="w-full min-w-[650px] text-left text-sm">
        <thead className="bg-slate-50 text-xs font-semibold text-slate-500">
          <tr>
            {columns.map((column) => (
              <th
                key={column.key}
                className="whitespace-nowrap px-5 py-3.5 font-semibold"
              >
                {column.label}
              </th>
            ))}
          </tr>
        </thead>

        <tbody className="divide-y divide-slate-100 bg-white">
          {rows.length === 0 ? (
            <tr>
              <td
                colSpan={columns.length}
                className="px-5 py-12 text-center text-slate-400"
              >
                {emptyMessage}
              </td>
            </tr>
          ) : (
            rows.map((row, index) => (
              <tr key={row.id ?? index} className="hover:bg-slate-50">
                {columns.map((column) => (
                  <td
                    key={column.key}
                    className="px-5 py-3.5 align-middle text-slate-600"
                  >
                    {column.render
                      ? column.render(row)
                      : (row[column.key] ?? "-")}
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}

// ======================================================
// LOGIN COMPONENT
// ======================================================

function Login({ onLogin }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [passkeyLoading, setPasskeyLoading] = useState(false);
  const [error, setError] = useState("");

  const submit = async (event) => {
    event.preventDefault();
    setError("");
    setLoading(true);

    try {
      const body = new URLSearchParams();
      body.append("username", username.trim());
      body.append("password", password);

      const response = await API.post("/auth/login", body, {
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
        },
      });

      if (!response.data.access_token) {
        throw new Error("Login token was not returned.");
      }

      localStorage.setItem("token", response.data.access_token);
      await onLogin();
    } catch (err) {
      setError(err.response?.data?.detail || err.message || "Login failed.");
    } finally {
      setLoading(false);
    }
  };

  const loginWithPasskey = async () => {
    setError("");

    if (!username.trim()) {
      setError("Please enter your username first.");
      return;
    }

    setPasskeyLoading(true);

    try {
      const optionsResponse = await API.post("/webauthn/login/options", null, {
        params: {
          username: username.trim(),
        },
      });

      const credential = await startAuthentication({
        optionsJSON: optionsResponse.data,
      });

      const verifyResponse = await API.post(
        "/webauthn/login/verify",
        credential,
        {
          params: {
            username: username.trim(),
          },
        },
      );

      const token = verifyResponse.data.access_token;

      if (!token) {
        throw new Error("Authentication token was not returned.");
      }

      localStorage.setItem("token", token);
      await onLogin();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.message ||
          "Windows Hello login failed.",
      );
    } finally {
      setPasskeyLoading(false);
    }
  };

  return (
    <div className="grid min-h-screen w-full bg-white lg:grid-cols-2">
      <section className="relative hidden flex-col justify-between overflow-hidden bg-[#10132f] p-12 text-white lg:flex xl:p-16">
        <div className="pointer-events-none absolute -right-32 -top-32 h-96 w-96 rounded-full bg-indigo-600/20 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-40 -left-32 h-96 w-96 rounded-full bg-blue-500/20 blur-3xl" />

        <div className="relative z-10 flex items-center gap-4">
          <div className="rounded-2xl bg-indigo-600 p-3 shadow-lg shadow-indigo-950/40">
            <BriefcaseBusiness size={28} />
          </div>

          <div>
            <h2 className="text-xl font-bold leading-tight">
              Workforce Intelligence
            </h2>
            <p className="mt-0.5 text-sm text-slate-400">
              Enterprise Management Platform
            </p>
          </div>
        </div>

        <div className="relative z-10 max-w-xl">
          <h1 className="text-4xl font-bold leading-[1.15] tracking-tight xl:text-5xl">
            Manage your workforce with{" "}
            <span className="text-indigo-400">confidence.</span>
          </h1>

          <p className="mt-6 max-w-lg text-base leading-7 text-slate-300">
            One platform to manage employee attendance, work schedules, leave
            requests and workforce performance.
          </p>

          <div className="mt-10 grid grid-cols-2 gap-4">
            <div className="rounded-2xl border border-white/10 bg-white/5 p-5">
              <div className="mb-4 inline-flex rounded-lg bg-indigo-500/15 p-2 text-indigo-300">
                <Users size={20} />
              </div>
              <p className="text-sm font-semibold">Employee management</p>
              <p className="mt-1 text-xs leading-5 text-slate-400">
                Centralized workforce records
              </p>
            </div>

            <div className="rounded-2xl border border-white/10 bg-white/5 p-5">
              <div className="mb-4 inline-flex rounded-lg bg-indigo-500/15 p-2 text-indigo-300">
                <CalendarCheck size={20} />
              </div>
              <p className="text-sm font-semibold">Smart attendance</p>
              <p className="mt-1 text-xs leading-5 text-slate-400">
                Track daily work activity
              </p>
            </div>
          </div>
        </div>

        <p className="relative z-10 text-xs text-slate-500">
          © 2026 Workforce Intelligence System. All rights reserved.
        </p>
      </section>

      <section className="flex min-h-screen items-center justify-center bg-slate-50 px-6 py-12 sm:px-12">
        <div className="w-full max-w-md">
          <div className="mb-10 flex items-center gap-3 lg:hidden">
            <div className="rounded-xl bg-indigo-600 p-2.5 text-white">
              <BriefcaseBusiness size={22} />
            </div>
            <p className="text-lg font-bold text-slate-900">
              Workforce Intelligence
            </p>
          </div>

          <div className="mb-8">
            <div className="mb-5 inline-flex rounded-2xl bg-indigo-100 p-3.5 text-indigo-600">
              <UserCircle size={28} />
            </div>

            <h2 className="text-3xl font-bold tracking-tight text-slate-900">
              Sign in to your account
            </h2>

            <p className="mt-2 text-sm leading-6 text-slate-500">
              Enter your credentials or use Windows Hello.
            </p>
          </div>

          {error && <Alert>{error}</Alert>}

          <form onSubmit={submit} className="space-y-5">
            <div>
              <label htmlFor="username" className={labelClass}>
                Username
              </label>

              <div className="relative">
                <User
                  size={18}
                  className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
                />

                <input
                  id="username"
                  required
                  autoComplete="username"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="Enter your username"
                  className={`${inputClass} pl-11`}
                />
              </div>
            </div>

            <div>
              <label htmlFor="password" className={labelClass}>
                Password
              </label>

              <div className="relative">
                <Lock
                  size={18}
                  className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
                />

                <input
                  id="password"
                  required
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
                  className={`${inputClass} pl-11 pr-12`}
                />

                <button
                  type="button"
                  onClick={() => setShowPassword((value) => !value)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  className="absolute right-3 top-1/2 -translate-y-1/2 rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={loading || passkeyLoading}
              className={`${primaryBtn} w-full py-3.5 shadow-lg shadow-indigo-200`}
            >
              {loading ? "Signing in..." : "Sign in"}
            </button>
          </form>

          <div className="my-6 flex items-center gap-3">
            <div className="h-px flex-1 bg-slate-200" />
            <span className="text-xs font-medium text-slate-400">OR</span>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <button
            type="button"
            onClick={loginWithPasskey}
            disabled={loading || passkeyLoading}
            className="flex w-full items-center justify-center gap-3 rounded-xl border border-indigo-200 bg-white px-5 py-3.5 text-sm font-semibold text-indigo-700 shadow-sm transition hover:bg-indigo-50 disabled:opacity-60"
          >
            {passkeyLoading ? (
              <RefreshCw size={19} className="animate-spin" />
            ) : (
              <Lock size={19} />
            )}

            {passkeyLoading
              ? "Verifying Passkey..."
              : "Login with Windows Hello"}
          </button>

          <p className="mt-3 text-center text-xs text-slate-400">
            Use your registered device passkey, fingerprint, face or PIN.
          </p>

          <p className="mt-10 border-t border-slate-200 pt-6 text-center text-xs text-slate-400">
            Secure Enterprise Workforce Management
          </p>
        </div>
      </section>
    </div>
  );
}

// ======================================================
// DASHBOARD HOME
// ======================================================

function DashboardHome({ user, isAdmin }) {
  const [employees, setEmployees] = useState([]);
  const [attendance, setAttendance] = useState([]);
  const [leaves, setLeaves] = useState([]);
  const [loading, setLoading] = useState(true);

  const loadData = async () => {
    setLoading(true);

    try {
      if (isAdmin) {
        const employeeResponse = await API.get("/employees");
        const employeeList = employeeResponse.data || [];
        setEmployees(employeeList);

        const attendanceResults = await Promise.all(
          employeeList.map(async (employee) => {
            try {
              const response = await API.get(
                `/attendance/employee/${employee.id}`,
              );

              return (response.data || []).map((item) => ({
                ...item,
                employee_name:
                  employee.full_name || employee.name || employee.username,
              }));
            } catch {
              return [];
            }
          }),
        );

        const leaveResults = await Promise.all(
          employeeList.map(async (employee) => {
            try {
              const response = await API.get(`/leaves/employee/${employee.id}`);
              return response.data || [];
            } catch {
              return [];
            }
          }),
        );

        setAttendance(attendanceResults.flat());
        setLeaves(leaveResults.flat());
      } else if (user.employee_id) {
        const [attendanceResponse, leaveResponse] = await Promise.all([
          API.get(`/attendance/employee/${user.employee_id}`),
          API.get(`/leaves/employee/${user.employee_id}`),
        ]);

        setAttendance(attendanceResponse.data || []);
        setLeaves(leaveResponse.data || []);
      }
    } catch (error) {
      console.error("Dashboard loading error:", error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [user.employee_id, isAdmin]);

  if (loading) return <Loading />;

  const todayRecords = attendance.filter(
    (item) => String(item.attendance_date).slice(0, 10) === today(),
  );

  const present = todayRecords.filter((item) =>
    ["present", "late"].includes(String(item.status).toLowerCase()),
  ).length;

  const late = todayRecords.filter(
    (item) => String(item.status).toLowerCase() === "late",
  ).length;

  const pending = leaves.filter(
    (item) => String(item.status).toLowerCase() === "pending",
  ).length;

  const recentRecords = [...attendance]
    .sort((a, b) =>
      String(b.attendance_date).localeCompare(String(a.attendance_date)),
    )
    .slice(0, 8);

  return (
    <div>
      <PageTitle
        title={`Welcome, ${user.full_name || user.username || "User"}`}
        description="Here is an overview of your workforce activity."
        action={
          <button onClick={loadData} className={outlineBtn}>
            <RefreshCw size={16} /> Refresh
          </button>
        }
      />

      <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
        {isAdmin && (
          <StatCard
            title="Total Employees"
            value={employees.length}
            icon={Users}
            color="bg-indigo-50 text-indigo-600"
          />
        )}

        <StatCard
          title="Present Today"
          value={present}
          icon={CalendarCheck}
          color="bg-emerald-50 text-emerald-600"
        />

        <StatCard
          title="Late Today"
          value={late}
          icon={Clock}
          color="bg-amber-50 text-amber-600"
        />

        <StatCard
          title="Pending Leaves"
          value={pending}
          icon={CalendarDays}
          color="bg-blue-50 text-blue-600"
        />
      </div>

      <div className={`mt-8 ${cardClass}`}>
        <h2 className="mb-5 text-lg font-bold text-slate-900">
          Recent Attendance
        </h2>

        <DataTable
          columns={[
            ...(isAdmin ? [{ key: "employee_name", label: "Employee" }] : []),
            {
              key: "attendance_date",
              label: "Date",
              render: (row) => formatDate(row.attendance_date),
            },
            {
              key: "check_in",
              label: "Check In",
              render: (row) => formatTime(row.check_in),
            },
            {
              key: "check_out",
              label: "Check Out",
              render: (row) => formatTime(row.check_out),
            },
            {
              key: "status",
              label: "Status",
              render: (row) => <StatusBadge status={row.status} />,
            },
          ]}
          rows={recentRecords}
        />
      </div>
    </div>
  );
}

// ======================================================
// EMPLOYEES PAGE - UPDATED
// ======================================================

function EmployeesPage() {
  const [employees, setEmployees] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const [form, setForm] = useState({
    employee_code: "",
    full_name: "",
    email: "",
    department: "",
    designation: "",
    joining_date: today(),
    username: "",
    password: "",
  });

  const loadEmployees = async () => {
    setLoading(true);
    setError("");

    try {
      const response = await API.get("/employees");
      setEmployees(response.data || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load employees.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadEmployees();
  }, []);

  const handleChange = (event) => {
    const { name, value } = event.target;

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }));
  };

  const addEmployee = async (event) => {
    event.preventDefault();

    setSaving(true);
    setError("");
    setMessage("");

    try {
      await API.post("/employees", form);

      setMessage("Employee and login account created successfully!");

      setForm({
        employee_code: "",
        full_name: "",
        email: "",
        department: "",
        designation: "",
        joining_date: today(),
        username: "",
        password: "",
      });

      setShowForm(false);

      await loadEmployees();
    } catch (err) {
      const detail = err.response?.data?.detail;

      setError(
        Array.isArray(detail)
          ? detail.map((item) => item.msg).join(", ")
          : detail || "Unable to create employee.",
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <div>
      <PageTitle
        title="Employee Management"
        description="Manage employee information and login accounts."
        action={
          <div className="flex flex-wrap gap-2">
            <button onClick={loadEmployees} className={outlineBtn}>
              <RefreshCw size={16} /> Refresh
            </button>

            <button
              onClick={() => {
                setShowForm((value) => !value);
                setError("");
                setMessage("");
              }}
              className={primaryBtn}
            >
              <Plus size={17} />
              {showForm ? "Close Form" : "Add New Employee"}
            </button>
          </div>
        }
      />

      {message && <Alert type="success">{message}</Alert>}
      {error && <Alert>{error}</Alert>}

      {showForm && (
        <form onSubmit={addEmployee} className={`mb-8 ${cardClass}`}>
          <h2 className="mb-2 text-lg font-bold text-slate-900">
            Add New Employee
          </h2>

          <p className="mb-6 text-sm text-slate-500">
            Enter employee details and create their login credentials.
          </p>

          <h3 className="mb-4 text-sm font-bold text-indigo-600">
            Employee Information
          </h3>

          <div className="grid gap-5 md:grid-cols-2">
            <div>
              <label className={labelClass}>Employee Code *</label>
              <input
                required
                name="employee_code"
                value={form.employee_code}
                onChange={handleChange}
                placeholder="Example: EMP004"
                className={inputClass}
              />
            </div>

            <div>
              <label className={labelClass}>Full Name *</label>
              <input
                required
                name="full_name"
                value={form.full_name}
                onChange={handleChange}
                placeholder="Enter employee name"
                className={inputClass}
              />
            </div>

            <div>
              <label className={labelClass}>Email Address *</label>
              <input
                required
                type="email"
                name="email"
                value={form.email}
                onChange={handleChange}
                placeholder="employee@company.com"
                className={inputClass}
              />
            </div>

            <div>
              <label className={labelClass}>Department *</label>
              <input
                required
                name="department"
                value={form.department}
                onChange={handleChange}
                placeholder="Example: IT"
                className={inputClass}
              />
            </div>

            <div>
              <label className={labelClass}>Designation *</label>
              <input
                required
                name="designation"
                value={form.designation}
                onChange={handleChange}
                placeholder="Example: Software Engineer"
                className={inputClass}
              />
            </div>

            <div>
              <label className={labelClass}>Joining Date *</label>
              <input
                required
                type="date"
                name="joining_date"
                value={form.joining_date}
                onChange={handleChange}
                className={inputClass}
              />
            </div>
          </div>

          <div className="my-7 border-t border-slate-100" />

          <h3 className="mb-4 text-sm font-bold text-indigo-600">
            Employee Login Credentials
          </h3>

          <div className="grid gap-5 md:grid-cols-2">
            <div>
              <label className={labelClass}>Username *</label>
              <input
                required
                minLength={3}
                name="username"
                value={form.username}
                onChange={handleChange}
                placeholder="Create username"
                autoComplete="off"
                className={inputClass}
              />
            </div>

            <div>
              <label className={labelClass}>Temporary Password *</label>
              <input
                required
                minLength={8}
                type="password"
                name="password"
                value={form.password}
                onChange={handleChange}
                placeholder="Minimum 8 characters"
                autoComplete="new-password"
                className={inputClass}
              />
            </div>
          </div>

          <div className="mt-7 flex flex-wrap gap-3">
            <button type="submit" disabled={saving} className={primaryBtn}>
              {saving ? (
                <RefreshCw size={17} className="animate-spin" />
              ) : (
                <Plus size={17} />
              )}

              {saving ? "Creating Employee..." : "Save Employee"}
            </button>

            <button
              type="button"
              onClick={() => setShowForm(false)}
              className={outlineBtn}
            >
              Cancel
            </button>
          </div>
        </form>
      )}

      <div className={cardClass}>
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-lg font-bold text-slate-900">
            Employee Directory
          </h2>

          <span className="rounded-lg bg-indigo-50 px-3 py-1.5 text-sm font-semibold text-indigo-700">
            Total: {employees.length}
          </span>
        </div>

        {loading ? (
          <Loading />
        ) : (
          <DataTable
            columns={[
              { key: "id", label: "ID" },
              { key: "employee_code", label: "Employee Code" },
              {
                key: "full_name",
                label: "Employee Name",
              },
              { key: "email", label: "Email" },
              { key: "department", label: "Department" },
              { key: "designation", label: "Designation" },
              {
                key: "joining_date",
                label: "Joining Date",
                render: (row) => formatDate(row.joining_date),
              },
              {
                key: "is_active",
                label: "Status",
                render: (row) => (
                  <StatusBadge
                    status={row.is_active === false ? "Inactive" : "Active"}
                  />
                ),
              },
            ]}
            rows={employees}
            emptyMessage="No employees available."
          />
        )}
      </div>
    </div>
  );
}

// ======================================================
// ATTENDANCE PAGE
// ======================================================

function AttendancePage({ user, isAdmin }) {
  const [records, setRecords] = useState([]);
  const [employees, setEmployees] = useState([]);

  const [selectedEmployee, setSelectedEmployee] = useState(
    user.employee_id ? String(user.employee_id) : "",
  );

  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const employeeId = isAdmin ? selectedEmployee : user.employee_id;

  const loadEmployees = async () => {
    if (!isAdmin) return;

    try {
      const response = await API.get("/employees");
      setEmployees(response.data || []);

      if (!selectedEmployee && response.data?.length) {
        setSelectedEmployee(String(response.data[0].id));
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load employees.");
    }
  };

  const loadRecords = async (id = employeeId) => {
    if (!id) {
      setRecords([]);
      setLoading(false);
      return;
    }

    setLoading(true);

    try {
      const response = await API.get(`/attendance/employee/${id}`);
      setRecords(response.data || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load attendance.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadEmployees();
  }, []);

  useEffect(() => {
    loadRecords(employeeId);
  }, [employeeId]);

  const performAction = async (action) => {
    setMessage("");
    setError("");

    try {
      await API.post(`/attendance/${action}/${user.employee_id}`);

      setMessage("Attendance action completed successfully.");
      await loadRecords(user.employee_id);
    } catch (err) {
      setError(err.response?.data?.detail || "Action could not be completed.");
    }
  };

  const actionBtn =
    "flex items-center justify-center gap-2 rounded-xl px-4 py-3.5 text-sm font-semibold text-white shadow-sm transition";

  return (
    <div>
      <PageTitle
        title="Attendance Management"
        description="Track employee check-in, check-out and daily attendance."
      />

      {!isAdmin && (
        <div className="mb-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <button
            onClick={() => performAction("check-in")}
            className={`${actionBtn} bg-emerald-600 hover:bg-emerald-700`}
          >
            <CheckCircle size={18} /> Check In
          </button>

          <button
            onClick={() => performAction("check-out")}
            className={`${actionBtn} bg-indigo-600 hover:bg-indigo-700`}
          >
            <LogOut size={18} /> Check Out
          </button>

          <button
            onClick={() => performAction("break/start")}
            className={`${actionBtn} bg-amber-500 hover:bg-amber-600`}
          >
            <Coffee size={18} /> Start Break
          </button>

          <button
            onClick={() => performAction("break/end")}
            className={`${actionBtn} bg-slate-700 hover:bg-slate-800`}
          >
            <Clock size={18} /> End Break
          </button>
        </div>
      )}

      {message && <Alert type="success">{message}</Alert>}
      {error && <Alert>{error}</Alert>}

      {isAdmin && (
        <div className="mb-6 max-w-sm">
          <label className={labelClass}>Select employee</label>

          <select
            value={selectedEmployee}
            onChange={(e) => setSelectedEmployee(e.target.value)}
            className={inputClass}
          >
            <option value="">Choose employee</option>

            {employees.map((employee) => (
              <option key={employee.id} value={employee.id}>
                {employee.full_name || employee.name || employee.username}
              </option>
            ))}
          </select>
        </div>
      )}

      <div className={cardClass}>
        <h2 className="mb-5 text-lg font-bold text-slate-900">
          Attendance History
        </h2>

        {loading ? (
          <Loading />
        ) : (
          <DataTable
            columns={[
              {
                key: "attendance_date",
                label: "Date",
                render: (row) => formatDate(row.attendance_date),
              },
              {
                key: "check_in",
                label: "Check In",
                render: (row) => formatTime(row.check_in),
              },
              {
                key: "check_out",
                label: "Check Out",
                render: (row) => formatTime(row.check_out),
              },
              {
                key: "work_hours",
                label: "Work Hours",
                render: (row) => row.work_hours ?? "-",
              },
              {
                key: "status",
                label: "Status",
                render: (row) => <StatusBadge status={row.status} />,
              },
            ]}
            rows={records}
          />
        )}
      </div>
    </div>
  );
}

// ======================================================
// LEAVE PAGE
// ======================================================

function LeavePage({ user, isAdmin }) {
  const [leaves, setLeaves] = useState([]);

  const [form, setForm] = useState({
    leave_type: "Casual",
    start_date: "",
    end_date: "",
    reason: "",
  });

  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const loadLeaves = async () => {
    setLoading(true);
    setError("");

    try {
      if (isAdmin) {
        const employeeResponse = await API.get("/employees");
        const employeeList = employeeResponse.data || [];

        const results = await Promise.all(
          employeeList.map(async (employee) => {
            try {
              const response = await API.get(`/leaves/employee/${employee.id}`);

              return (response.data || []).map((leave) => ({
                ...leave,
                employee_name:
                  employee.full_name || employee.name || employee.username,
              }));
            } catch {
              return [];
            }
          }),
        );

        setLeaves(results.flat());
      } else {
        const response = await API.get(`/leaves/employee/${user.employee_id}`);

        setLeaves(response.data || []);
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load leave records.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadLeaves();
  }, []);

  const applyLeave = async (event) => {
    event.preventDefault();
    setMessage("");
    setError("");

    try {
      await API.post("/leaves", {
        employee_id: user.employee_id,
        ...form,
      });

      setMessage("Leave application submitted successfully.");

      setForm({
        leave_type: "Casual",
        start_date: "",
        end_date: "",
        reason: "",
      });

      await loadLeaves();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to submit leave.");
    }
  };

  const updateStatus = async (leaveId, status) => {
    setMessage("");
    setError("");

    try {
      await API.put(`/leaves/${leaveId}/status`, null, {
        params: { status },
      });

      setMessage(`Leave ${status.toLowerCase()} successfully.`);

      await loadLeaves();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to update leave status.");
    }
  };

  return (
    <div>
      <PageTitle
        title="Leave Management"
        description="Apply for leave or review employee leave requests."
      />

      {message && <Alert type="success">{message}</Alert>}
      {error && <Alert>{error}</Alert>}

      {!isAdmin && (
        <form onSubmit={applyLeave} className={`mb-8 ${cardClass}`}>
          <h2 className="mb-5 text-lg font-bold text-slate-900">
            Apply for Leave
          </h2>

          <div className="grid gap-5 md:grid-cols-2">
            <div>
              <label className={labelClass}>Leave type</label>

              <select
                value={form.leave_type}
                onChange={(e) =>
                  setForm({
                    ...form,
                    leave_type: e.target.value,
                  })
                }
                className={inputClass}
              >
                <option>Casual</option>
                <option>Sick</option>
                <option>Annual</option>
              </select>
            </div>

            <div>
              <label className={labelClass}>Reason</label>

              <input
                required
                value={form.reason}
                onChange={(e) =>
                  setForm({
                    ...form,
                    reason: e.target.value,
                  })
                }
                placeholder="Enter reason"
                className={inputClass}
              />
            </div>

            <div>
              <label className={labelClass}>Start date</label>

              <input
                required
                type="date"
                value={form.start_date}
                onChange={(e) =>
                  setForm({
                    ...form,
                    start_date: e.target.value,
                  })
                }
                className={inputClass}
              />
            </div>

            <div>
              <label className={labelClass}>End date</label>

              <input
                required
                type="date"
                min={form.start_date || undefined}
                value={form.end_date}
                onChange={(e) =>
                  setForm({
                    ...form,
                    end_date: e.target.value,
                  })
                }
                className={inputClass}
              />
            </div>
          </div>

          <button className={`${primaryBtn} mt-6`}>
            <Plus size={17} /> Submit leave
          </button>
        </form>
      )}

      <div className={cardClass}>
        <h2 className="mb-5 text-lg font-bold text-slate-900">
          {isAdmin ? "Employee Leave Requests" : "My Leave History"}
        </h2>

        {loading ? (
          <Loading />
        ) : (
          <DataTable
            columns={[
              ...(isAdmin
                ? [
                    {
                      key: "employee_name",
                      label: "Employee",
                    },
                  ]
                : []),

              { key: "leave_type", label: "Leave Type" },

              {
                key: "start_date",
                label: "From",
                render: (row) => formatDate(row.start_date),
              },

              {
                key: "end_date",
                label: "To",
                render: (row) => formatDate(row.end_date),
              },

              { key: "reason", label: "Reason" },

              {
                key: "status",
                label: "Status",
                render: (row) => <StatusBadge status={row.status} />,
              },

              ...(isAdmin
                ? [
                    {
                      key: "actions",
                      label: "Actions",
                      render: (row) =>
                        String(row.status).toLowerCase() === "pending" ? (
                          <div className="flex gap-2">
                            <button
                              onClick={() => updateStatus(row.id, "Approved")}
                              className="rounded-lg bg-emerald-50 p-2 text-emerald-700 hover:bg-emerald-100"
                              title="Approve"
                            >
                              <CheckCircle size={17} />
                            </button>

                            <button
                              onClick={() => updateStatus(row.id, "Rejected")}
                              className="rounded-lg bg-rose-50 p-2 text-rose-700 hover:bg-rose-100"
                              title="Reject"
                            >
                              <XCircle size={17} />
                            </button>
                          </div>
                        ) : (
                          "-"
                        ),
                    },
                  ]
                : []),
            ]}
            rows={leaves}
          />
        )}
      </div>
    </div>
  );
}

// ======================================================
// SHIFTS PAGE
// ======================================================

function ShiftsPage() {
  const [shifts, setShifts] = useState([]);
  const [employees, setEmployees] = useState([]);

  const [form, setForm] = useState({
    shift_name: "",
    start_time: "09:00",
    end_time: "18:00",
    grace_period_minutes: 10,
  });

  const [employeeId, setEmployeeId] = useState("");
  const [shiftId, setShiftId] = useState("");
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const loadData = async () => {
    setLoading(true);
    setError("");

    try {
      const [shiftResponse, employeeResponse] = await Promise.all([
        API.get("/shifts"),
        API.get("/employees"),
      ]);

      setShifts(shiftResponse.data || []);
      setEmployees(employeeResponse.data || []);
    } catch (err) {
      setError(
        err.response?.data?.detail || "Unable to load shift information.",
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const createShift = async (event) => {
    event.preventDefault();
    setMessage("");
    setError("");

    try {
      await API.post("/shifts", {
        ...form,
        grace_period_minutes: Number(form.grace_period_minutes),
      });

      setMessage("Shift created successfully.");

      setForm({
        shift_name: "",
        start_time: "09:00",
        end_time: "18:00",
        grace_period_minutes: 10,
      });

      await loadData();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to create shift.");
    }
  };

  const assignShift = async (event) => {
    event.preventDefault();
    setMessage("");
    setError("");

    try {
      await API.put(`/employees/${employeeId}/assign-shift`, null, {
        params: {
          shift_id: Number(shiftId),
        },
      });

      setMessage("Shift assigned successfully.");
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to assign shift.");
    }
  };

  return (
    <div>
      <PageTitle
        title="Shift Management"
        description="Create work shifts and assign them to employees."
      />

      {message && <Alert type="success">{message}</Alert>}
      {error && <Alert>{error}</Alert>}

      <div className="grid gap-6 xl:grid-cols-2">
        <form onSubmit={createShift} className={cardClass}>
          <h2 className="mb-5 text-lg font-bold text-slate-900">
            Create Shift
          </h2>

          <div className="space-y-5">
            <div>
              <label className={labelClass}>Shift name</label>

              <input
                required
                value={form.shift_name}
                onChange={(e) =>
                  setForm({
                    ...form,
                    shift_name: e.target.value,
                  })
                }
                placeholder="Example: General Shift"
                className={inputClass}
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className={labelClass}>Start time</label>

                <input
                  required
                  type="time"
                  value={form.start_time}
                  onChange={(e) =>
                    setForm({
                      ...form,
                      start_time: e.target.value,
                    })
                  }
                  className={inputClass}
                />
              </div>

              <div>
                <label className={labelClass}>End time</label>

                <input
                  required
                  type="time"
                  value={form.end_time}
                  onChange={(e) =>
                    setForm({
                      ...form,
                      end_time: e.target.value,
                    })
                  }
                  className={inputClass}
                />
              </div>
            </div>

            <div>
              <label className={labelClass}>Grace period (minutes)</label>

              <input
                type="number"
                min="0"
                value={form.grace_period_minutes}
                onChange={(e) =>
                  setForm({
                    ...form,
                    grace_period_minutes: e.target.value,
                  })
                }
                className={inputClass}
              />
            </div>
          </div>

          <button className={`${primaryBtn} mt-6`}>
            <Plus size={17} /> Create shift
          </button>
        </form>

        <form onSubmit={assignShift} className={cardClass}>
          <h2 className="mb-5 text-lg font-bold text-slate-900">
            Assign Shift
          </h2>

          <div className="space-y-5">
            <div>
              <label className={labelClass}>Employee</label>

              <select
                required
                value={employeeId}
                onChange={(e) => setEmployeeId(e.target.value)}
                className={inputClass}
              >
                <option value="">Select employee</option>

                {employees.map((employee) => (
                  <option key={employee.id} value={employee.id}>
                    {employee.full_name || employee.name || employee.username}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className={labelClass}>Shift</label>

              <select
                required
                value={shiftId}
                onChange={(e) => setShiftId(e.target.value)}
                className={inputClass}
              >
                <option value="">Select shift</option>

                {shifts.map((shift) => (
                  <option key={shift.id} value={shift.id}>
                    {shift.shift_name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <button
            className={`${primaryBtn} mt-6 bg-slate-900 hover:bg-slate-800`}
          >
            Assign shift
          </button>
        </form>
      </div>

      <div className={`mt-8 ${cardClass}`}>
        <h2 className="mb-5 text-lg font-bold text-slate-900">
          Available Shifts
        </h2>

        {loading ? (
          <Loading />
        ) : (
          <DataTable
            columns={[
              { key: "id", label: "Shift ID" },
              { key: "shift_name", label: "Shift Name" },
              {
                key: "start_time",
                label: "Start Time",
                render: (row) => formatTime(row.start_time),
              },
              {
                key: "end_time",
                label: "End Time",
                render: (row) => formatTime(row.end_time),
              },
              {
                key: "grace_period_minutes",
                label: "Grace Period",
                render: (row) => `${row.grace_period_minutes ?? 0} min`,
              },
            ]}
            rows={shifts}
          />
        )}
      </div>
    </div>
  );
}

// ======================================================
// REPORTS PAGE
// ======================================================

function ReportsPage() {
  const [employees, setEmployees] = useState([]);
  const [records, setRecords] = useState([]);
  const [month, setMonth] = useState(today().slice(0, 7));

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadReports = async () => {
    setLoading(true);
    setError("");

    try {
      const response = await API.get("/employees");
      const employeeList = response.data || [];

      setEmployees(employeeList);

      const results = await Promise.all(
        employeeList.map(async (employee) => {
          try {
            const attendanceResponse = await API.get(
              `/attendance/employee/${employee.id}`,
            );

            return (attendanceResponse.data || []).map((item) => ({
              ...item,
              employee_name:
                employee.full_name || employee.name || employee.username,
              department: employee.department || "Not assigned",
            }));
          } catch {
            return [];
          }
        }),
      );

      setRecords(results.flat());
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load report data.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadReports();
  }, []);

  const filtered = records.filter(
    (item) => String(item.attendance_date || "").slice(0, 7) === month,
  );

  const present = filtered.filter((item) =>
    ["present", "late"].includes(String(item.status).toLowerCase()),
  ).length;

  const late = filtered.filter(
    (item) => String(item.status).toLowerCase() === "late",
  ).length;

  const departmentCounts = employees.reduce((result, employee) => {
    const department = employee.department || "Not assigned";

    result[department] = (result[department] || 0) + 1;
    return result;
  }, {});

  return (
    <div>
      <PageTitle
        title="Workforce Reports"
        description="Review attendance and department information."
        action={
          <button onClick={loadReports} className={outlineBtn}>
            <RefreshCw size={16} /> Refresh
          </button>
        }
      />

      <div className="mb-6 max-w-xs">
        <label className={labelClass}>Select month</label>

        <input
          type="month"
          value={month}
          onChange={(e) => setMonth(e.target.value)}
          className={inputClass}
        />
      </div>

      {error && <Alert>{error}</Alert>}

      {loading ? (
        <Loading />
      ) : (
        <>
          <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard
              title="Total Employees"
              value={employees.length}
              icon={Users}
              color="bg-indigo-50 text-indigo-600"
            />

            <StatCard
              title="Attendance Records"
              value={filtered.length}
              icon={CalendarCheck}
              color="bg-blue-50 text-blue-600"
            />

            <StatCard
              title="Present Records"
              value={present}
              icon={CheckCircle}
              color="bg-emerald-50 text-emerald-600"
            />

            <StatCard
              title="Late Records"
              value={late}
              icon={Clock}
              color="bg-amber-50 text-amber-600"
            />
          </div>

          <div className={`mt-8 ${cardClass}`}>
            <h2 className="mb-5 text-lg font-bold text-slate-900">
              Department Overview
            </h2>

            <DataTable
              columns={[
                {
                  key: "department",
                  label: "Department",
                },
                {
                  key: "count",
                  label: "Employee Count",
                },
              ]}
              rows={Object.entries(departmentCounts).map(
                ([department, count], index) => ({
                  id: index,
                  department,
                  count,
                }),
              )}
            />
          </div>

          <div className={`mt-8 ${cardClass}`}>
            <h2 className="mb-5 text-lg font-bold text-slate-900">
              Monthly Attendance Details
            </h2>

            <DataTable
              columns={[
                {
                  key: "employee_name",
                  label: "Employee",
                },
                {
                  key: "department",
                  label: "Department",
                },
                {
                  key: "attendance_date",
                  label: "Date",
                  render: (row) => formatDate(row.attendance_date),
                },
                {
                  key: "check_in",
                  label: "Check In",
                  render: (row) => formatTime(row.check_in),
                },
                {
                  key: "check_out",
                  label: "Check Out",
                  render: (row) => formatTime(row.check_out),
                },
                {
                  key: "status",
                  label: "Status",
                  render: (row) => <StatusBadge status={row.status} />,
                },
              ]}
              rows={filtered}
            />
          </div>
        </>
      )}
    </div>
  );
}

// ======================================================
// NAVIGATION
// ======================================================

const navigation = [
  {
    id: "dashboard",
    label: "Dashboard",
    icon: LayoutDashboard,
  },
  {
    id: "employees",
    label: "Employees",
    icon: Users,
    admin: true,
  },
  {
    id: "attendance",
    label: "Attendance",
    icon: CalendarCheck,
  },
  {
    id: "leaves",
    label: "Leave Management",
    icon: CalendarDays,
  },
  {
    id: "shifts",
    label: "Shift Management",
    icon: Clock,
    admin: true,
  },
  {
    id: "reports",
    label: "Reports & Analytics",
    icon: BarChart3,
    admin: true,
  },
];

// ======================================================
// MAIN APP
// ======================================================

export default function App() {
  const [user, setUser] = useState(null);
  const [page, setPage] = useState("dashboard");
  const [checking, setChecking] = useState(true);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const [passkeyLoading, setPasskeyLoading] = useState(false);
  const [passkeyMessage, setPasskeyMessage] = useState("");

  const loadUser = async () => {
    const token = localStorage.getItem("token");

    if (!token) {
      setUser(null);
      setChecking(false);
      return;
    }

    try {
      const response = await API.get("/auth/me");
      setUser(response.data);
    } catch (error) {
      console.error("Authentication error:", error);
      localStorage.removeItem("token");
      setUser(null);
    } finally {
      setChecking(false);
    }
  };

  useEffect(() => {
    loadUser();
  }, []);

  const registerPasskey = async () => {
    setPasskeyLoading(true);
    setPasskeyMessage("");

    try {
      const optionsResponse = await API.post("/webauthn/register/options");

      const credential = await startRegistration({
        optionsJSON: optionsResponse.data,
      });

      await API.post("/webauthn/register/verify", credential);

      setPasskeyMessage("Windows Hello passkey registered successfully.");
    } catch (err) {
      setPasskeyMessage(
        err.response?.data?.detail ||
          err.message ||
          "Passkey registration failed.",
      );
    } finally {
      setPasskeyLoading(false);
    }
  };

  const logout = () => {
    localStorage.removeItem("token");
    setUser(null);
    setPage("dashboard");
    setPasskeyMessage("");
  };

  if (checking) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-100 text-slate-500">
        <RefreshCw className="mr-2 animate-spin" size={20} />
        Checking session...
      </div>
    );
  }

  if (!user) {
    return <Login onLogin={loadUser} />;
  }

  const isAdmin = String(user.role || "").toLowerCase() === "admin";

  const visibleNavigation = navigation.filter((item) => !item.admin || isAdmin);

  const pageContent = {
    dashboard: <DashboardHome user={user} isAdmin={isAdmin} />,
    employees: <EmployeesPage />,
    attendance: <AttendancePage user={user} isAdmin={isAdmin} />,
    leaves: <LeavePage user={user} isAdmin={isAdmin} />,
    shifts: <ShiftsPage />,
    reports: <ReportsPage />,
  };

  return (
    <div className="min-h-screen bg-slate-100">
      {sidebarOpen && (
        <button
          aria-label="Close sidebar"
          onClick={() => setSidebarOpen(false)}
          className="fixed inset-0 z-40 bg-slate-950/50 lg:hidden"
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-50 flex w-64 flex-col bg-slate-950 text-white transition-transform duration-200 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-white/10 px-5">
          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-indigo-500 p-2.5">
              <BriefcaseBusiness size={20} />
            </div>

            <div>
              <p className="text-sm font-bold leading-tight">Workforce</p>
              <p className="text-xs text-slate-400">Intelligence System</p>
            </div>
          </div>

          <button
            onClick={() => setSidebarOpen(false)}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-white/5 lg:hidden"
          >
            <X size={20} />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-4 py-6">
          <p className="mb-3 px-3 text-xs font-semibold text-slate-500">
            Main menu
          </p>

          <nav className="space-y-1">
            {visibleNavigation.map((item) => {
              const Icon = item.icon;
              const active = page === item.id;

              return (
                <button
                  key={item.id}
                  onClick={() => {
                    setPage(item.id);
                    setSidebarOpen(false);
                  }}
                  className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-medium transition ${
                    active
                      ? "bg-indigo-600 text-white shadow-lg shadow-indigo-950/30"
                      : "text-slate-400 hover:bg-white/5 hover:text-white"
                  }`}
                >
                  <Icon size={18} />
                  {item.label}
                </button>
              );
            })}
          </nav>
        </div>

        <div className="border-t border-white/10 p-4">
          <button
            onClick={registerPasskey}
            disabled={passkeyLoading}
            className="mb-3 flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-3 py-3 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:opacity-60"
          >
            {passkeyLoading ? (
              <RefreshCw size={17} className="animate-spin" />
            ) : (
              <Lock size={17} />
            )}

            {passkeyLoading ? "Registering..." : "Register Windows Hello"}
          </button>

          {passkeyMessage && (
            <p className="mb-3 text-xs text-slate-300">{passkeyMessage}</p>
          )}

          <div className="mb-3 flex items-center gap-3 rounded-xl bg-white/5 p-3">
            <div className="rounded-full bg-indigo-500/20 p-2 text-indigo-300">
              <UserCircle size={20} />
            </div>

            <div className="min-w-0">
              <p className="truncate text-sm font-semibold">
                {user.full_name || user.username}
              </p>

              <p className="text-xs capitalize text-slate-400">
                {user.role || "Employee"}
              </p>
            </div>
          </div>

          <button
            onClick={logout}
            className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-slate-400 transition hover:bg-rose-500/10 hover:text-rose-300"
          >
            <LogOut size={18} />
            Sign out
          </button>
        </div>
      </aside>

      <div className="min-h-screen min-w-0 lg:ml-64">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200 bg-white/95 px-4 backdrop-blur sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
            >
              <Menu size={22} />
            </button>

            <div>
              <p className="text-sm font-bold leading-tight text-slate-800">
                Workforce Management
              </p>

              <p className="hidden text-xs text-slate-400 sm:block">
                Enterprise Dashboard
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden text-right sm:block">
              <p className="text-sm font-semibold leading-tight text-slate-800">
                {user.full_name || user.username}
              </p>

              <p className="text-xs capitalize text-slate-400">{user.role}</p>
            </div>

            <div className="rounded-full bg-indigo-50 p-2.5 text-indigo-600">
              <UserCircle size={20} />
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1600px] min-w-0 p-4 sm:p-6 lg:p-8">
          {pageContent[page] || pageContent.dashboard}
        </main>
      </div>
    </div>
  );
}
