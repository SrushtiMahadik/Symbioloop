import React, { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Bell, Menu, Search } from "lucide-react";
import Sidebar from "./Sidebar";
import { api, getToken, getUser } from "../api";

export default function AppShell({ children }) {
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const notifRef = useRef(null);
  const user = getUser();

  const loadNotifications = useCallback(async () => {
    if (!getToken()) {
      setNotifications([]);
      setUnreadCount(0);
      return;
    }
    try {
      const data = await api("/api/notifications");
      setNotifications(data.items || []);
      setUnreadCount(data.unread_count || 0);
    } catch {
      // Keep the shell usable if notifications fail to load.
    }
  }, []);

  useEffect(() => {
    loadNotifications();
    const onRefresh = () => loadNotifications();
    window.addEventListener("symbioloop-notifications-changed", onRefresh);
    window.addEventListener("symbioloop-auth-changed", onRefresh);
    return () => {
      window.removeEventListener("symbioloop-notifications-changed", onRefresh);
      window.removeEventListener("symbioloop-auth-changed", onRefresh);
    };
  }, [loadNotifications]);

  useEffect(() => {
    const onKey = e => {
      if (e.key === "Escape") {
        setOpen(false);
        setNotifOpen(false);
      }
    };
    const onClickOutside = e => {
      if (notifRef.current && !notifRef.current.contains(e.target)) {
        setNotifOpen(false);
      }
    };
    window.addEventListener("keydown", onKey);
    window.addEventListener("mousedown", onClickOutside);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("mousedown", onClickOutside);
    };
  }, []);

  const toggleNotifications = () => {
    const next = !notifOpen;
    setNotifOpen(next);
    if (next) loadNotifications();
  };

  const handleNotificationClick = async n => {
    if (!n.is_read) {
      try {
        await api(`/api/notifications/${n.id}/read`, { method: "PATCH" });
        setNotifications(list => list.map(item => (item.id === n.id ? { ...item, is_read: true } : item)));
        setUnreadCount(count => Math.max(0, count - 1));
      } catch {
        // Ignore read error and still navigate.
      }
    }
    setNotifOpen(false);
    navigate("/exchanges");
  };

  const markAllRead = async () => {
    try {
      await api("/api/notifications/read-all", { method: "POST" });
      setNotifications(list => list.map(item => ({ ...item, is_read: true })));
      setUnreadCount(0);
    } catch {
      // Ignore error cleanly.
    }
  };

  return (
    <div className="app-shell">
      <Sidebar open={open} onClose={() => setOpen(false)} />
      <div className={"scrim" + (open ? " show" : "")} onClick={() => setOpen(false)} />
      <main className="main">
        <header className="topbar">
          <button className="menu-btn" aria-label="Open menu" aria-expanded={open} onClick={() => setOpen(true)}>
            <Menu size={21} />
          </button>
          <div className="search">
            <Search size={17} />
            <input aria-label="Search" placeholder="Search materials, industries..." />
          </div>
          <div className="top-actions">
            <div className="notif-wrap" ref={notifRef}>
              <button
                type="button"
                className="notif-btn"
                aria-label="Notifications"
                aria-expanded={notifOpen}
                onClick={toggleNotifications}
              >
                <Bell size={18} />
                {unreadCount > 0 && <span className="notif-badge">{unreadCount > 99 ? "99+" : unreadCount}</span>}
              </button>
              {notifOpen && (
                <div className="notif-menu" role="menu">
                  <div className="notif-head">
                    <b>Notifications</b>
                    {unreadCount > 0 && (
                      <button type="button" className="link-btn notif-mark-all" onClick={markAllRead}>
                        Mark all read
                      </button>
                    )}
                  </div>
                  <div className="notif-list">
                    {notifications.length === 0 ? (
                      <p className="notif-empty">No notifications yet.</p>
                    ) : (
                      notifications.map(n => (
                        <button
                          type="button"
                          key={n.id}
                          className={"notif-item" + (n.is_read ? "" : " unread")}
                          onClick={() => handleNotificationClick(n)}
                        >
                          <b>{n.title}</b>
                          <span>{n.message}</span>
                          <small>{new Date(n.created_at).toLocaleString()}</small>
                        </button>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>
            <button className="profile-pill" onClick={() => navigate("/profile")}>
              <span>{(user?.name || "S").slice(0, 1).toUpperCase()}</span>
              <div>
                <b>{user?.name || "SymbioLoop Industry"}</b>
                <small>{user?.industry_type || "Industry Account"}</small>
              </div>
            </button>
          </div>
        </header>
        <div className="page">{children}</div>
      </main>
    </div>
  );
}
