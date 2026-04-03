import type { PropsWithChildren } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { logout } from "../lib/api";

const links = [
  { to: "/", label: "Genel Durum" },
  { to: "/documents", label: "Belgeler" },
  { to: "/documents/upload", label: "Belge Yukleme" },
  { to: "/activity", label: "Aktivite" },
  { to: "/counterparties", label: "Cariler" },
  { to: "/settings", label: "Ayarlar" },
];

export function Layout({ children }: PropsWithChildren) {
  const navigate = useNavigate();

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div>
          <div className="brand">
            <span className="brand-kicker">YZ OCR</span>
            <h1>On Muhasebe</h1>
          </div>
          <nav className="nav-list">
            {links.map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                end={link.to === "/"}
                className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}
              >
                {link.label}
              </NavLink>
            ))}
          </nav>
        </div>
        <button
          className="ghost-button"
          onClick={() => {
            logout();
            navigate("/login");
          }}
        >
          Oturumu Kapat
        </button>
      </aside>
      <main className="page-content">{children}</main>
    </div>
  );
}
