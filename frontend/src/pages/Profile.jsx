import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import axios from 'axios'

const API_URL = 'http://127.0.0.1:8000'

function Profile() {
  const navigate = useNavigate()

  const [profile, setProfile] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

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
          return
        }

        setError(
          err.response?.data?.detail ||
            'Unable to load your profile.',
        )
      } finally {
        setLoading(false)
      }
    }

    fetchProfile()
  }, [navigate])

  if (loading) {
    return (
      <div className="profile-page">
        <p>Loading profile...</p>
      </div>
    )
  }

  return (
    <div className="profile-page">
      {error && <div className="auth-error">{error}</div>}

      {profile && (
        <div className="profile-card">
          <div className="profile-card-header">
            <div className="profile-avatar">
              {profile.full_name?.charAt(0).toUpperCase() || 'U'}
            </div>

            <div>
              <h2>{profile.full_name}</h2>
              <p>{profile.email}</p>
            </div>
          </div>

          <div className="profile-details">
            <div className="profile-detail">
              <span>Full Name</span>
              <strong>{profile.full_name}</strong>
            </div>

            <div className="profile-detail">
              <span>Email Address</span>
              <strong>{profile.email}</strong>
            </div>

            <div className="profile-detail">
              <span>User ID</span>
              <strong>{profile.user_id}</strong>
            </div>

            <div className="profile-detail">
              <span>Account Status</span>
              <strong className="account-status">Active</strong>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default Profile