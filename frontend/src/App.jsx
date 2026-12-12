import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import ProtectedRoute from "./components/ProtectedRoute";
import SiteLayout from "./components/SiteLayout";
import LandingPage from "./pages/LandingPage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import DashboardPage from "./pages/DashboardPage";
import ParkingPage from "./pages/ParkingPage";
import ParkingLotPage from "./pages/ParkingLotPage";
import ProfilePage from "./pages/ProfilePage";
import "./App.css";

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route element={<SiteLayout />}>
            <Route index element={<LandingPage />} />

            <Route path="login" element={<LoginPage requiredRole="user" />} />
            <Route path="admin/login" element={<LoginPage requiredRole="admin" />} />

            <Route path="register" element={<RegisterPage />} />
            <Route path="parking" element={<ParkingPage />} />
            <Route path="parking/:lotId" element={<ParkingLotPage />} />

            <Route element={<ProtectedRoute requiredRole="user" />}>
              <Route path="dashboard" element={<DashboardPage />} />
            </Route>

            <Route element={<ProtectedRoute />}>
              <Route path="profile" element={<ProfilePage />} />
            </Route>

            <Route element={<ProtectedRoute requiredRole="admin" />}>
              <Route path="admin" element={<DashboardPage adminView />} />
            </Route>
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
