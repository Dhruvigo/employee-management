import { useState } from "react";
import {
  Form,
  Input,
  Button,
  Checkbox,
  Typography,
  Card,
  message,
} from "antd";

import {
  UserOutlined,
  LockOutlined,
  MailOutlined,
} from "@ant-design/icons";

import { useNavigate } from "react-router-dom";

import api from "../../services/api";
import { useAuth } from "../../context/AuthContext";

import "../../App.css";

const { Title, Text } = Typography;

function Login() {
  const [loading, setLoading] = useState(false);

  const navigate = useNavigate();
  const { login } = useAuth();

  const handleLogin = async (values) => {
    setLoading(true);

    try {
      // Authenticate with FastAPI
      const loginResponse = await api.post("/auth/login", {
        email: values.email,
        password: values.password,
      });

      const { access_token, refresh_token } = loginResponse.data;

      // Store JWT tokens
      localStorage.setItem("access_token", access_token);
      localStorage.setItem("refresh_token", refresh_token);

      // Get logged-in user details
      const userResponse = await api.get("/auth/me");

      const user = userResponse.data;

      // Save user in AuthContext
      login(user);

      message.success("Login successful!");

      // Redirect based on role
      if (user.role === "admin") {
        navigate("/admin/dashboard");
      } else if (user.role === "employee") {
        navigate("/employee/dashboard");
      } else {
        message.error("Invalid user role");
      }
    } catch (error) {
      localStorage.removeItem("access_token");
      localStorage.removeItem("refresh_token");

      const errorMessage =
        error.response?.data?.detail ||
        "Login failed. Please check your credentials.";

      message.error(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-page">
      <div className="login-left">
        <div className="brand">
          <div className="brand-icon">H</div>
          <span>HRM</span>
        </div>

        <div className="login-illustration">
          <div className="illustration-card">
            <div className="illustration-header">
              <div className="avatar-circle">
                <UserOutlined />
              </div>

              <div>
                <div className="fake-line large"></div>
                <div className="fake-line small"></div>
              </div>
            </div>

            <div className="illustration-stats">
              <div className="mini-stat">
                <span>Employees</span>
                <strong>126</strong>
              </div>

              <div className="mini-stat">
                <span>Attendance</span>
                <strong>94%</strong>
              </div>
            </div>

            <div className="fake-chart">
              <div style={{ height: "40%" }}></div>
              <div style={{ height: "70%" }}></div>
              <div style={{ height: "50%" }}></div>
              <div style={{ height: "90%" }}></div>
              <div style={{ height: "65%" }}></div>
              <div style={{ height: "80%" }}></div>
            </div>
          </div>
        </div>

        <div className="left-content">
          <Title level={2}>
            Manage your workforce
            <br />
            <span>smarter and easier.</span>
          </Title>

          <Text>
            A centralized platform to manage employees,
            attendance, payroll and HR operations.
          </Text>
        </div>

        <div className="left-footer">
          © 2026 Employee Management System
        </div>
      </div>

      <div className="login-right">
        <Card className="login-card" bordered={false}>
          <div className="login-heading">
            <Title level={2}>Welcome Back!</Title>

            <Text type="secondary">
              Please enter your details to sign in.
            </Text>
          </div>

          <Form
            layout="vertical"
            onFinish={handleLogin}
            requiredMark={false}
          >
            <Form.Item
              label="Email Address"
              name="email"
              rules={[
                {
                  required: true,
                  message: "Please enter your email",
                },
                {
                  type: "email",
                  message: "Please enter a valid email",
                },
              ]}
            >
              <Input
                size="large"
                prefix={<MailOutlined />}
                placeholder="Enter your email"
              />
            </Form.Item>

            <Form.Item
              label="Password"
              name="password"
              rules={[
                {
                  required: true,
                  message: "Please enter your password",
                },
              ]}
            >
              <Input.Password
                size="large"
                prefix={<LockOutlined />}
                placeholder="Enter your password"
              />
            </Form.Item>

            <div className="login-options">
              <Checkbox>Remember me</Checkbox>

              <a href="#forgot-password">
                Forgot password?
              </a>
            </div>

            <Form.Item>
              <Button
                type="primary"
                htmlType="submit"
                size="large"
                block
                loading={loading}
                className="login-button"
              >
                Sign In
              </Button>
            </Form.Item>
          </Form>

          <div className="login-bottom">
            <Text type="secondary">
              Employee Management System
            </Text>
          </div>
        </Card>
      </div>
    </div>
  );
}

export default Login;
