import { Navigate, Outlet, useLocation } from "react-router-dom";
import { LoaderCircle } from "lucide-react";
import { useAuth } from "../context/useAuth";

export default function ProtectedRoute({ requiredRole }) {
  const { isAuthenticated, isAdmin, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="flex min-h-[55vh] items-center justify-center">
        <LoaderCircle className="h-8 w-8 animate-spin text-cyan-400" />
      </div>
    );
  }

  if (!isAuthenticated) {
    const loginPath = requiredRole === "admin" ? "/admin/login" : "/login";

    return (
      <Navigate to={loginPath} replace state={{ from: location }} />
    );
  }

  if (requiredRole === "admin" && !isAdmin) {
    return <Navigate to="/dashboard" replace />;
  }

  if (requiredRole === "user" && isAdmin) {
    return <Navigate to="/admin" replace />;
  }

  return <Outlet />;
}
