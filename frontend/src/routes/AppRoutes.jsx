import { Routes, Route, Navigate } from "react-router-dom";
import {
  DashboardOutlined,
  TeamOutlined,
  CalendarOutlined,
  UserOutlined,
  DollarOutlined,
  FileTextOutlined,
  BellOutlined,
  SettingOutlined,
} from "@ant-design/icons";

import Login from "../pages/auth/Login";
import { useAuth } from "../context/AuthContext";
import { useEffect, useState } from "react";
import api from "../services/api";
import "./Dashboard.css";
import { message } from "antd";
const adminMenu = [
  { label: "Dashboard", icon: <DashboardOutlined /> },
  { label: "Employees", icon: <TeamOutlined /> },
  { label: "Attendance", icon: <CalendarOutlined /> },
  { label: "Departments", icon: <UserOutlined /> },
  { label: "Payroll", icon: <DollarOutlined /> },
  { label: "Reports", icon: <FileTextOutlined /> },
  { label: "Notifications", icon: <BellOutlined /> },
  { label: "Settings", icon: <SettingOutlined /> },
];

const employeeMenu = [
  { label: "Dashboard", icon: <DashboardOutlined /> },
  { label: "My Attendance", icon: <CalendarOutlined /> },
  { label: "My Profile", icon: <UserOutlined /> },
  { label: "My Salary", icon: <DollarOutlined /> },
  { label: "My Leave", icon: <FileTextOutlined /> },
  { label: "Notifications", icon: <BellOutlined /> },
];

function DashboardLayout({ title, role, menu, stats }) {
  const { user } = useAuth();
  const [attendanceData, setAttendanceData] = useState([]);
  const [attendanceLoading, setAttendanceLoading] = useState(false);

  useEffect(() => {
    // The monthly-attendance endpoint is protected for Admin users.
    if (role !== "Admin") return;

    const fetchAttendance = async () => {
      setAttendanceLoading(true);
      try {
        const response = await api.get("/dashboard/monthly-attendance");
        const payload = response.data;
        console.log("Monthly Attendance API Response:", payload);

        // Accept either an array response or a common wrapper object.
        const rows = Array.isArray(payload)
          ? payload
          : Array.isArray(payload?.data)
          ? payload.data
          : Array.isArray(payload?.attendance)
          ? payload.attendance
          : Array.isArray(payload?.monthly_attendance)
          ? payload.monthly_attendance
          : Array.isArray(payload?.results)
          ? payload.results
          : [];

        setAttendanceData(rows);
      } catch (error) {
        console.error("Monthly Attendance API Error:", error);
        message.error("Unable to load attendance chart");
        setAttendanceData([]);
      } finally {
        setAttendanceLoading(false);
      }
    };

    fetchAttendance();
  }, [role]);

  return (
    <div className="dashboard-layout">
      {/* Sidebar */}
      <aside className="dashboard-sidebar">
        <div className="dashboard-brand">
          <div className="dashboard-brand-icon">H</div>
          <span>HRM</span>
        </div>

        <div className="sidebar-section-title">MAIN MENU</div>

        <nav className="dashboard-menu">
          {menu.map((item, index) => (
            <div
              key={item.label}
              className={`dashboard-menu-item ${
                index === 0 ? "active" : ""
              }`}
            >
              <span className="menu-icon">{item.icon}</span>
              <span>{item.label}</span>
            </div>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="sidebar-user">
            <div className="sidebar-user-avatar">
              <UserOutlined />
            </div>

            <div>
              <strong>{user?.name || "User"}</strong>
              <span>{role}</span>
            </div>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="dashboard-main">
        <header className="dashboard-header">
          <div>
            <h2>{title}</h2>
            <p>Welcome back, {user?.name || "User"}!</p>
          </div>

          <div className="dashboard-header-actions">
            <input
              type="text"
              placeholder="Search anything here..."
              className="dashboard-search"
            />

            <button className="notification-button">
              <BellOutlined />
            </button>
          </div>
        </header>

        {/* Statistics */}
        <section className="dashboard-stats">
          {stats.map((stat) => (
            <div className="dashboard-stat-card" key={stat.title}>
              <div className="stat-card-top">
                <span>{stat.title}</span>
                <span className="stat-icon">{stat.icon}</span>
              </div>

              <h1>{stat.value}</h1>

              <div className="stat-card-bottom">
                <span className="stat-positive">{stat.change}</span>
                <span>{stat.description}</span>
              </div>
            </div>
          ))}
        </section>

        {/* Attendance Chart */}
        <section className="dashboard-content-grid">
          <div className="dashboard-panel attendance-panel">
            <div className="panel-header">
              <div>
                <h3>Daily Attendance Statistics</h3>
                <p>Attendance overview for this week</p>
              </div>

              <select defaultValue="weekly">
                <option value="weekly">Weekly</option>
                <option value="monthly">Monthly</option>
              </select>
            </div>

            <div className="attendance-chart">
              {attendanceLoading ? (
                <p>Loading attendance...</p>
              ) : role !== "Admin" ? (
                <p>Attendance chart is available on the Admin dashboard.</p>
              ) : attendanceData.length === 0 ? (
                <p>No attendance data available.</p>
              ) : (
                attendanceData.map((item, index) => {
                  const label =
                    item.day ??
                    item.date ??
                    item.weekday ??
                    item.month ??
                    item.label ??
                    `Item ${index + 1}`;

                  const count = Number(
                    item.present ??
                    item.present_count ??
                    item.total_present ??
                    item.attendance ??
                    item.count ??
                    item.value ??
                    0
                  );

                  const maximum = Math.max(
                    ...attendanceData.map((row) =>
                      Number(
                        row.present ??
                        row.present_count ??
                        row.total_present ??
                        row.attendance ??
                        row.count ??
                        row.value ??
                        0
                      )
                    ),
                    1
                  );

                  const height = Math.max((count / maximum) * 100, 5);

                  return (
                    <div className="chart-column" key={`${label}-${index}`}>
                      <div
                        className="chart-bar"
                        style={{ height: `${height}%` }}
                        title={`${label}: ${count} present`}
                      />
                      <span>{String(label)}</span>
                    </div>
                  );
                })
              )}
            </div>
          </div>

          <div className="dashboard-panel notice-panel">
            <div className="panel-header">
              <div>
                <h3>Notice Board</h3>
                <p>Latest announcements</p>
              </div>
            </div>

            <div className="notice-item">
              <div className="notice-dot green" />
              <div>
                <strong>Welcome to HRM</strong>
                <p>Welcome to the Employee Management System.</p>
              </div>
            </div>

            <div className="notice-item">
              <div className="notice-dot orange" />
              <div>
                <strong>Attendance Reminder</strong>
                <p>Please ensure your attendance is updated daily.</p>
              </div>
            </div>

            <div className="notice-item">
              <div className="notice-dot blue" />
              <div>
                <strong>System Announcement</strong>
                <p>Check your dashboard for the latest updates.</p>
              </div>
            </div>
          </div>
        </section>

        {/* Bottom Section */}
        <section className="dashboard-panel">
          <div className="panel-header">
            <div>
              <h3>{role === "Admin" ? "Employee Overview" : "My Activity"}</h3>
              <p>Your recent dashboard activity</p>
            </div>
          </div>

          <div className="dashboard-empty-state">
            <TeamOutlined />
            <p>Static dashboard design</p>
            <span>Dynamic data will be connected later.</span>
          </div>
        </section>
      </main>
    </div>
  );
}


function AdminDashboard() {
  const [stats, setStats] = useState([
    {
      title: "Total Employees",
      value: "Loading...",
      change: "",
      description: "Registered employees",
      icon: <TeamOutlined />,
    },
    {
      title: "Today Present",
      value: "Loading...",
      change: "",
      description: "Present employees",
      icon: <CalendarOutlined />,
    },
    {
      title: "Today Absent",
      value: "Loading...",
      change: "",
      description: "Absent employees",
      icon: <UserOutlined />,
    },
    {
      title: "Total Departments",
      value: "Loading...",
      change: "",
      description: "Departments",
      icon: <FileTextOutlined />,
    },
  ]);

  useEffect(() => {
    const fetchDashboardStats = async () => {
      try {
        const response = await api.get("/dashboard/summary");

        const data = response.data;

        console.log("Dashboard Summary:", data);

        setStats([
          {
            title: "Total Employees",
            value: data.total_employees ?? 0,
            change: "",
            description: "Registered employees",
            icon: <TeamOutlined />,
          },
          {
            title: "Today Present",
            value: data.present_today ?? 0,
            change: "",
            description: "Present employees",
            icon: <CalendarOutlined />,
          },
          {
            title: "Today Absent",
            value: data.absent_today ?? 0,
            change: "",
            description: "Absent employees",
            icon: <UserOutlined />,
          },
          {
            title: "Total Departments",
            value: data.total_departments ?? 0,
            change: "",
            description: "Departments",
            icon: <FileTextOutlined />,
          },
        ]);
      } catch (error) {
        console.error("Dashboard API Error:", error);

        message.error("Unable to load dashboard statistics");
      }
    };

    fetchDashboardStats();
  }, []);

  return (
    <DashboardLayout
      title="Admin Dashboard"
      role="Admin"
      menu={adminMenu}
      stats={stats}
    />
  );
}


function EmployeeDashboard() {
  const stats = [
    {
      title: "My Attendance",
      value: "22 Days",
      change: "95%",
      description: "attendance rate",
      icon: <CalendarOutlined />,
    },
    {
      title: "Leave Balance",
      value: "12 Days",
      change: "Available",
      description: "remaining leave",
      icon: <FileTextOutlined />,
    },
    {
      title: "Monthly Salary",
      value: "₹35,000",
      change: "Paid",
      description: "current month",
      icon: <DollarOutlined />,
    },
    {
      title: "Working Hours",
      value: "176 Hrs",
      change: "This month",
      description: "total hours",
      icon: <UserOutlined />,
    },
  ];

  return (
    <DashboardLayout
      title="Employee Dashboard"
      role="Employee"
      menu={employeeMenu}
      stats={stats}
    />
  );
}

function ProtectedRoute({ children, role }) {
  const { user } = useAuth();

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (role && user.role !== role) {
    return <Navigate to="/login" replace />;
  }

  return children;
}

function AppRoutes() {
  const { user } = useAuth();

  return (
    <Routes>
      <Route
        path="/login"
        element={
          user ? (
            <Navigate
              to={
                user.role === "admin"
                  ? "/admin/dashboard"
                  : "/employee/dashboard"
              }
              replace
            />
          ) : (
            <Login />
          )
        }
      />

      <Route
        path="/admin/dashboard"
        element={
          <ProtectedRoute role="admin">
            <AdminDashboard />
          </ProtectedRoute>
        }
      />

      <Route
        path="/employee/dashboard"
        element={
          <ProtectedRoute role="employee">
            <EmployeeDashboard />
          </ProtectedRoute>
        }
      />

      <Route
        path="*"
        element={<Navigate to="/login" replace />}
      />
    </Routes>
  );
}

export default AppRoutes;
