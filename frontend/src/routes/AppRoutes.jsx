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
  LoginOutlined,
  PlusCircleOutlined,
  EditOutlined,
  ClockCircleOutlined,
} from "@ant-design/icons";

import Login from "../pages/auth/Login";
import { useAuth } from "../context/AuthContext";
import { useEffect, useState } from "react";
import api from "../services/api";
import "./Dashboard.css";
import { message, Table, Tag } from "antd";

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

  // Employee weekly attendance chart state
  const [employeeWeeklyAttendance, setEmployeeWeeklyAttendance] = useState([]);
  const [employeeAttendanceLoading, setEmployeeAttendanceLoading] = useState(false);

  // Employee Overview state
  const [employees, setEmployees] = useState([]);
  const [employeesLoading, setEmployeesLoading] = useState(false);
  const [employeesTotal, setEmployeesTotal] = useState(0);

  // Employee recent activity state
  const [activities, setActivities] = useState([]);
  const [activitiesLoading, setActivitiesLoading] = useState(false);
  const [activityPage, setActivityPage] = useState(1);
  const ACTIVITY_PAGE_SIZE = 10;

  useEffect(() => {
    // The monthly-attendance endpoint is protected for Admin users.
    if (role !== "Admin") return;

    const fetchAttendance = async () => {
      setAttendanceLoading(true);
      try {
        const response = await api.get("/dashboard/monthly-attendance");
        const payload = response.data;
        console.log("Monthly Attendance API Response:", payload);

        const attendance = payload?.attendance || {};
        const rows = [
          { day: "Present", present: Number(attendance.present ?? 0) },
          { day: "Half Day", present: Number(attendance.half_day ?? 0) },
          { day: "Absent", present: Number(attendance.absent ?? 0) },
        ];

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

  useEffect(() => {
    if (role !== "Employee") return;

    const fetchEmployeeWeeklyAttendance = async () => {
      setEmployeeAttendanceLoading(true);

      try {
        // This endpoint returns records only for the authenticated employee.
        const response = await api.get("/attendance/my-records");
        const records = Array.isArray(response.data) ? response.data : [];

        console.log("Employee Attendance Records:", records);

        // Calculate Monday to Sunday for the current week using local dates.
        const today = new Date();
        const monday = new Date(today);
        const dayOfWeek = today.getDay();
        const difference = dayOfWeek === 0 ? -6 : 1 - dayOfWeek;

        monday.setDate(today.getDate() + difference);
        monday.setHours(0, 0, 0, 0);

        const weeklyData = [];

        for (let i = 0; i < 7; i++) {
          const currentDate = new Date(monday);
          currentDate.setDate(monday.getDate() + i);

          const dateString = [
            currentDate.getFullYear(),
            String(currentDate.getMonth() + 1).padStart(2, "0"),
            String(currentDate.getDate()).padStart(2, "0"),
          ].join("-");

          const record = records.find((item) =>
            String(item.attendance_date).slice(0, 10) === dateString
          );

          const status = String(record?.status || "no_record")
            .toLowerCase()
            .replaceAll("-", "_")
            .replaceAll(" ", "_");

          weeklyData.push({
            day: currentDate.toLocaleDateString("en-US", { weekday: "short" }),
            date: dateString,
            status,
          });
        }

        setEmployeeWeeklyAttendance(weeklyData);
      } catch (error) {
        console.error("Employee Weekly Attendance API Error:", error);
        message.error("Unable to load employee attendance");
        setEmployeeWeeklyAttendance([]);
      } finally {
        setEmployeeAttendanceLoading(false);
      }
    };

    fetchEmployeeWeeklyAttendance();
  }, [role]);

  useEffect(() => {
    if (role !== "Employee") return;

    const fetchMyActivity = async () => {
      setActivitiesLoading(true);
      try {
        // This endpoint uses the authenticated user's ID on the backend.
        // Fetch the activity list once; Ant Design handles page slicing locally.
        // Backend currently caps limit at 100.
        const response = await api.get("/audit-logs/my-activity", {
          params: { skip: 0, limit: 100 },
        });
        const allActivityData = Array.isArray(response.data) ? response.data : [];
        setActivities(allActivityData);
      } catch (error) {
        console.error("My Activity API Error:", error);
        message.error("Unable to load your recent activity");
        setActivities([]);
      } finally {
        setActivitiesLoading(false);
      }
    };

    fetchMyActivity();
  }, [role]);

  useEffect(() => {
    if (role !== "Admin") return;

    const fetchEmployees = async () => {
      setEmployeesLoading(true);
      try {
        const response = await api.get("/employees/", {
          params: {
            sort_by: "id",
            order: "asc",
            page: 1,
            limit: 10,
          },
        });

        const data = response.data;
        setEmployees(data.employees || []);
        setEmployeesTotal(data.total || 0);
        console.log("Employees API Response:", data);
      } catch (error) {
        console.error("Employees API Error:", error);
        message.error("Unable to load employee overview");
        setEmployees([]);
        setEmployeesTotal(0);
      } finally {
        setEmployeesLoading(false);
      }
    };

    fetchEmployees();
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
              {role === "Employee" ? (
                employeeAttendanceLoading ? (
                  <p>Loading weekly attendance...</p>
                ) : employeeWeeklyAttendance.length === 0 ? (
                  <p>No weekly attendance data available.</p>
                ) : (
                  employeeWeeklyAttendance.map((item) => {
                    const statusClass =
                      item.status === "present"
                        ? "present"
                        : item.status === "half_day"
                        ? "half-day"
                        : item.status === "absent"
                        ? "absent"
                        : "no-record";

                    const statusLabel =
                      item.status === "no_record"
                        ? "No Record"
                        : item.status.replaceAll("_", " ").toUpperCase();

                    const barHeight = item.status === "no_record" ? 5 : 100;

                    return (
                      <div className="chart-column" key={item.date}>
                        <div
                          className={`chart-bar ${statusClass}`}
                          style={{ height: `${barHeight}%` }}
                          title={`${item.day}: ${statusLabel}`}
                        />
                        <span>{item.day}</span>
                      </div>
                    );
                  })
                )
              ) : attendanceLoading ? (
                <p>Loading attendance...</p>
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

          {role === "Admin" ? (
            <div className="employee-overview-container">
              <div className="employee-overview-summary">
                <span>
                  Total Employees: <strong>{employeesTotal}</strong>
                </span>
              </div>

              {employeesLoading ? (
                <div className="dashboard-empty-state">
                  <p>Loading employees...</p>
                </div>
              ) : employees.length === 0 ? (
                <div className="dashboard-empty-state">
                  <TeamOutlined />
                  <p>No employees found</p>
                </div>
              ) : (
                <div className="employee-overview-table-wrapper">
                  <table className="employee-overview-table">
                    <thead>
                      <tr>
                        <th>Employee Code</th>
                        <th>Employee Name</th>
                        <th>Email</th>
                        <th>Department</th>
                        <th>Designation</th>
                        <th>Status</th>
                      </tr>
                    </thead>

                    <tbody>
                      {employees.map((employee) => {
                        const employeeName = [
                          employee.first_name,
                          employee.last_name,
                        ]
                          .filter(Boolean)
                          .join(" ");

                        const departmentName =
                          employee.department_record?.name ||
                          employee.department ||
                          "N/A";

                        return (
                          <tr key={employee.id}>
                            <td>{employee.employee_code || "N/A"}</td>

                            <td>{employeeName || "N/A"}</td>

                            <td>{employee.email || "N/A"}</td>

                            <td>{departmentName}</td>

                            <td>{employee.designation || "N/A"}</td>

                            <td>
                              <span
                                className={`employee-status ${
                                  employee.status?.toLowerCase() === "active"
                                    ? "active"
                                    : "inactive"
                                }`}
                              >
                                {employee.status || "N/A"}
                              </span>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          ) : (
            <div className="my-activity-list" style={{ padding: "8px 4px" }}>
              <Table
                rowKey="id"
                loading={activitiesLoading}
                dataSource={activities}
                locale={{
                  emptyText: (
                    <div className="dashboard-empty-state">
                      <ClockCircleOutlined />
                      <p>No activity found</p>
                      <span>Your recent actions will appear here.</span>
                    </div>
                  ),
                }}
                columns={[
                  {
                    title: "Activity",
                    dataIndex: "description",
                    key: "description",
                    render: (description, record) => (
                      <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                        <span
                          style={{
                            width: 36,
                            height: 36,
                            minWidth: 36,
                            display: "inline-flex",
                            alignItems: "center",
                            justifyContent: "center",
                            borderRadius: "50%",
                            background:
                              String(record.action).toUpperCase() === "LOGIN"
                                ? "#e8f3ff"
                                : String(record.action).toUpperCase() === "CREATE"
                                ? "#e8f8ef"
                                : "#fff3e5",
                            color:
                              String(record.action).toUpperCase() === "LOGIN"
                                ? "#1677ff"
                                : String(record.action).toUpperCase() === "CREATE"
                                ? "#12a36a"
                                : "#f59e0b",
                          }}
                        >
                          {String(record.action).toUpperCase() === "LOGIN" ? (
                            <LoginOutlined />
                          ) : String(record.action).toUpperCase() === "CREATE" ? (
                            <PlusCircleOutlined />
                          ) : String(record.action).toUpperCase() === "UPDATE" ? (
                            <EditOutlined />
                          ) : (
                            <ClockCircleOutlined />
                          )}
                        </span>
                        <div>
                          <strong style={{ display: "block", color: "#263238", marginBottom: 4 }}>
                            {description || `${record.action || "ACTIVITY"} ${record.entity || "record"}`}
                          </strong>
                          <span style={{ color: "#8a929a", fontSize: 12 }}>
                            {record.entity || "Activity"} · {record.created_at
                              ? new Date(record.created_at).toLocaleString(undefined, {
                                  year: "numeric",
                                  month: "short",
                                  day: "numeric",
                                  hour: "2-digit",
                                  minute: "2-digit",
                                })
                              : "Date unavailable"}
                          </span>
                        </div>
                      </div>
                    ),
                  },
                  {
                    title: "Action",
                    dataIndex: "action",
                    key: "action",
                    align: "right",
                    render: (action) => {
                      const value = String(action || "ACTIVITY").toUpperCase();
                      const color = value === "LOGIN" ? "blue" : value === "CREATE" ? "green" : value === "UPDATE" ? "orange" : "default";
                      return <Tag color={color}>{value}</Tag>;
                    },
                  },
                ]}
                pagination={{
                  current: activityPage,
                  pageSize: ACTIVITY_PAGE_SIZE,
                  total: activities.length,
                  showSizeChanger: false,
                  showQuickJumper: false,
                  showTotal: (total, range) =>
                    `Showing ${range[0]}-${range[1]} of ${total} activities`,
                  onChange: (page) => setActivityPage(page),
                }}
                scroll={{ x: 600 }}
              />
            </div>
          )}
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
