import type { PropsWithChildren } from "react";
import { useDeferredValue, useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { getCounterparties, getDocuments, logout } from "../lib/api";
import { formatCurrency, formatDateTime } from "../lib/format";
import { belgeDurumuEtiketi, belgeTuruEtiketi } from "../lib/labels";
import type { CurrentUser } from "../lib/types";
import { useDebouncedValue } from "../lib/useDebouncedValue";

const links = [
  { to: "/", label: "Dashboard", caption: "Gelir, gider ve operasyon özeti" },
  { to: "/documents", label: "Belgeler", caption: "Tüm fiş, fatura ve irsaliyeler" },
  { to: "/documents/upload", label: "Yükleme", caption: "Belgeyi yükle ve işle" },
  { to: "/activity", label: "Aktivite", caption: "Sistem hareketleri ve denetim izi", adminOnly: true },
  { to: "/counterparties", label: "Cariler", caption: "Müşteri ve tedarikçi kartları" },
  { to: "/users", label: "Kullanıcılar", caption: "Rol ve yetki yönetimi", adminOnly: true },
  { to: "/settings", label: "Ayarlar", caption: "Sağlayıcı ve entegrasyon konfigürasyonu", adminOnly: true },
];

links.splice(4, 0, {
  to: "/accounting",
  label: "Hesap Planı",
  caption: "Kod bazlı gelir ve gider tablosu",
});

function getPageTitle(pathname: string): { eyebrow: string; title: string; summary: string } {
  if (pathname === "/") {
    return {
      eyebrow: "Finans merkezi",
      title: "Operasyon dashboard",
      summary: "Belgeleri, nakit akış sinyallerini ve inceleme kuyruğunu tek ekranda yönet.",
    };
  }
  if (pathname.startsWith("/documents/upload")) {
    return {
      eyebrow: "Akıllı yükleme",
      title: "Belge alımı",
      summary: "Fişi veya faturayı yükle, OCR ve extraction durumunu anlık izle.",
    };
  }
  if (pathname.startsWith("/documents/")) {
    return {
      eyebrow: "Belge inceleme",
      title: "Belge detayı",
      summary: "OCR sonucu, dosya önizlemesi ve muhasebe aktarımını tek akışta gör.",
    };
  }
  if (pathname.startsWith("/documents")) {
    return {
      eyebrow: "Belge havuzu",
      title: "Belge operasyonu",
      summary: "Filtrele, ara ve incelemeye düşen evrakları hızlı şekilde aksiyona çevir.",
    };
  }
  if (pathname.startsWith("/counterparties/")) {
    return {
      eyebrow: "Cari detay",
      title: "Cari hareket merkezi",
      summary: "Açık bakiye, belge geçmişi ve ödeme durumunu tek panelde incele.",
    };
  }
  if (pathname.startsWith("/counterparties")) {
    return {
      eyebrow: "Cari havuzu",
      title: "Müşteri ve tedarikçiler",
      summary: "Canlı ara, vergi no ile filtrele ve toplam hareketleri kontrol et.",
    };
  }
  if (pathname.startsWith("/activity")) {
    return {
      eyebrow: "Denetim izi",
      title: "Aktivite kayıtları",
      summary: "Sistem değişikliklerini ve kullanıcı hareketlerini satır satır takip et.",
    };
  }
  if (pathname.startsWith("/accounting")) {
    return {
      eyebrow: "Muhasebe planı",
      title: "Hesap planı dashboard",
      summary: "Kodların anlamını, borç/alacak hareketlerini ve gelir/gider dağılımını dönem bazında izle.",
    };
  }
  if (pathname.startsWith("/users")) {
    return {
      eyebrow: "Yetki yönetimi",
      title: "Kullanıcı yönetimi",
      summary: "Admin ve operatör rollerini tek merkezden kontrol et.",
    };
  }
  if (pathname.startsWith("/settings")) {
    return {
      eyebrow: "Sistem ayarları",
      title: "Sağlayıcı ve entegrasyonlar",
      summary: "OCR, LLM, SMTP ve muhasebe entegrasyonlarını merkezi olarak yönet.",
    };
  }
  return {
    eyebrow: "Ön muhasebe",
    title: "Operasyon merkezi",
    summary: "Belge işleme ve finans akışını tek bir arayüzden yönet.",
  };
}

type LayoutProps = PropsWithChildren<{
  currentUser: CurrentUser;
}>;

export function Layout({ children, currentUser }: LayoutProps) {
  const navigate = useNavigate();
  const location = useLocation();
  const [searchTerm, setSearchTerm] = useState("");
  const deferredSearch = useDeferredValue(searchTerm.trim());
  const debouncedSearch = useDebouncedValue(deferredSearch, 260);
  const shouldSearch = debouncedSearch.length >= 3;
  const pageCopy = getPageTitle(location.pathname);
  const todayLabel = new Intl.DateTimeFormat("tr-TR", {
    weekday: "long",
    day: "numeric",
    month: "long",
  }).format(new Date());

  useEffect(() => {
    setSearchTerm("");
  }, [location.pathname]);

  const { data: searchResults, isFetching: isSearching } = useQuery({
    queryKey: ["layout-search", debouncedSearch],
    enabled: shouldSearch,
    queryFn: async () => {
      const [documents, counterparties] = await Promise.all([
        getDocuments({ search: debouncedSearch, limit: 4 }),
        getCounterparties({ search: debouncedSearch, limit: 4 }),
      ]);
      return { documents, counterparties };
    },
  });

  const showSearchPanel = searchTerm.trim().length > 0;
  const visibleLinks = links.filter((link) => !link.adminOnly || currentUser.role_code === "admin");

  return (
    <div className="workspace-shell">
      <aside className="sidebar">
        <div className="sidebar-top">
          <div className="brand">
            <span className="brand-kicker">Ön Muhasebe AI</span>
            <h1>Atlas Panel</h1>
            <p className="sidebar-copy">
              Evrak akışını, cari sinyallerini ve muhasebe operasyonunu tek ekranda topla.
            </p>
          </div>
          <nav className="nav-list">
            {visibleLinks.map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                end={link.to === "/"}
                className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}
              >
                <span className="nav-link-title">{link.label}</span>
                <span className="nav-link-meta">{link.caption}</span>
              </NavLink>
            ))}
          </nav>
        </div>
        <div className="sidebar-footer">
          <div className="signal-card">
            <span className="eyebrow">Canlı durum</span>
            <strong>OpenAI ve belge akışı aktif</strong>
            <p>Kontrol paneli canlı API ile besleniyor. Aramalar 3 harften sonra anlık çalışır.</p>
          </div>
          <button
            className="ghost-button sidebar-logout"
            onClick={() => {
              logout();
              navigate("/login");
            }}
          >
            Oturumu kapat
          </button>
        </div>
      </aside>

      <div className="workspace-main">
        <header className="topbar">
          <div className="topbar-copy">
            <p className="eyebrow">{pageCopy.eyebrow}</p>
            <h2 className="page-title">{pageCopy.title}</h2>
            <p className="muted">{pageCopy.summary}</p>
          </div>
          <div className="topbar-actions">
            <div className={`command-search ${showSearchPanel ? "open" : ""}`}>
              <label className="search-input-shell">
                <span className="search-caption">Hızlı arama</span>
                <input
                  value={searchTerm}
                  onChange={(event) => setSearchTerm(event.target.value)}
                  placeholder="Belge no, cari ünvanı veya vergi no yaz"
                />
              </label>
              {showSearchPanel ? (
                <div className="search-results">
                  {searchTerm.trim().length < 3 ? (
                    <p className="muted">Canlı sonuç için en az 3 harf yaz.</p>
                  ) : null}
                  {searchTerm.trim().length >= 3 && isSearching ? (
                    <p className="muted">Sonuçlar yükleniyor...</p>
                  ) : null}
                  {shouldSearch && searchResults ? (
                    <>
                      <div className="search-section">
                        <div className="search-section-header">
                          <strong>Belgeler</strong>
                          <span>{searchResults.documents.length} kayıt</span>
                        </div>
                        {searchResults.documents.length ? (
                          searchResults.documents.map((document) => (
                            <Link
                              key={document.id}
                              to={`/documents/${document.id}`}
                              className="search-result-row"
                            >
                              <div>
                                <strong>{document.document_number ?? `Belge #${document.id}`}</strong>
                                <p className="muted">
                                  {belgeTuruEtiketi(document.document_type)} ·{" "}
                                  {belgeDurumuEtiketi(document.document_status)}
                                </p>
                              </div>
                              <div className="search-result-meta">
                                <strong>{formatCurrency(document.grand_total, document.currency)}</strong>
                                <span>{formatDateTime(document.created_at)}</span>
                              </div>
                            </Link>
                          ))
                        ) : (
                          <p className="muted">Eşleşen belge yok.</p>
                        )}
                      </div>
                      <div className="search-section">
                        <div className="search-section-header">
                          <strong>Cariler</strong>
                          <span>{searchResults.counterparties.length} kayıt</span>
                        </div>
                        {searchResults.counterparties.length ? (
                          searchResults.counterparties.map((counterparty) => (
                            <Link
                              key={counterparty.id}
                              to={`/counterparties/${counterparty.id}`}
                              className="search-result-row"
                            >
                              <div>
                                <strong>{counterparty.legal_name}</strong>
                                <p className="muted">{counterparty.tax_office ?? "Vergi dairesi yok"}</p>
                              </div>
                              <div className="search-result-meta">
                                <strong>{counterparty.tax_id ?? "-"}</strong>
                                <span>Cari kart</span>
                              </div>
                            </Link>
                          ))
                        ) : (
                          <p className="muted">Eşleşen cari yok.</p>
                        )}
                      </div>
                    </>
                  ) : null}
                </div>
              ) : null}
            </div>
            <div className="workspace-badge">
              <span className="eyebrow">Bugün</span>
              <strong>{todayLabel}</strong>
            </div>
          </div>
        </header>
        <main className="page-content">{children}</main>
      </div>
    </div>
  );
}
