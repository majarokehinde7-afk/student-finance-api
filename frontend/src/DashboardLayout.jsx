import { useEffect, useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import axios from 'axios'

const API_URL = 'http://127.0.0.1:8000'

function DashboardLayout() {
  const navigate = useNavigate()
  const location = useLocation()

  const [profile, setProfile] = useState(null)

  useEffect(() => {
    async function fetchProfile() {
      const token = sessionStorage.getItem('access_token')

      try {
        const response = await axios.get(`${API_URL}/profile`, {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        })

        setProfile(response.data)
      } catch (err) {
        if (err.response?.status === 401) {
          sessionStorage.removeItem('access_token')
          navigate('/login', { replace: true })
        }
      }
    }

    fetchProfile()
  }, [navigate])

  async function handleLogout() {
    const token = sessionStorage.getItem('access_token')

    try {
      await axios.post(
        `${API_URL}/logout`,
        {},
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      )
    } catch (err) {
      console.error('Logout request failed:', err)
    } finally {
      sessionStorage.removeItem('access_token')
      navigate('/login', { replace: true })
    }
  }

  const pageTitles = {
    '/dashboard': {
      title: 'Dashboard',
      subtitle: "Welcome back! Here's your financial overview.",
    },
    '/transactions': {
      title: 'Transactions',
      subtitle: 'Track and manage your income and expenses.',
    },
    '/budgets': {
      title: 'Budgets',
      subtitle: 'Manage your monthly spending limits.',
    },
    '/profile': {
      title: 'My Profile',
      subtitle: 'View and manage your account information.',
    },
  }

  const currentPage = pageTitles[location.pathname] || pageTitles['/dashboard']

  return (
    <div className="dashboard">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">S</div>
          <span>StudentFinance</span>
        </div>

        <div className="sidebar-section">
          <p className="sidebar-label">MENU</p>

          <nav className="navigation">
            <NavLink to="/dashboard" className="nav-link">
              <span>▦</span> Dashboard
            </NavLink>

            <NavLink to="/transactions" className="nav-link">
              <span>⇄</span> Transactions
            </NavLink>

            <NavLink to="/budgets" className="nav-link">
              <span>◷</span> Budgets
            </NavLink>

            <NavLink to="/profile" className="nav-link">
              <span>♙</span> Profile
            </NavLink>
          </nav>
        </div>

        <div className="sidebar-bottom">
          <button
            className="logout-button"
            onClick={handleLogout}
            type="button"
          >
            ⇥ Logout
          </button>

          <div className="help-card">
            <h4>Need help?</h4>
            <p>Manage your finances with confidence.</p>
            <button type="button">Get support</button>
          </div>

          <p className="sidebar-footer">StudentFinance v1.0</p>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <h2>{currentPage.title}</h2>
            <p>{currentPage.subtitle}</p>
          </div>

          <div className="topbar-right">
            <div className="user-profile">
              <div className="avatar">
                {profile?.full_name?.charAt(0).toUpperCase() || 'U'}
              </div>

              <div>
                <h4>{profile?.full_name || 'My Account'}</h4>
                <p>{profile?.email || 'Student'}</p>
              </div>
            </div>
          </div>
        </header>

        <div className="dashboard-body">
          <Outlet />

          <footer className="dashboard-footer">
            © 2026 StudentFinance. All rights reserved.
          </footer>
        </div>
      </main>
    </div>
  )
}

export default DashboardLayout