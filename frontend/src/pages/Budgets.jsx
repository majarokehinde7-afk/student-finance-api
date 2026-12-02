import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import axios from 'axios'

const API_URL = 'http://127.0.0.1:8000'

function formatCurrency(amount) {
  return `₦${Number(amount || 0).toLocaleString('en-NG', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`
}

function Budgets() {
  const navigate = useNavigate()

  const [budgets, setBudgets] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [showModal, setShowModal] = useState(false)
  const [editingBudget, setEditingBudget] = useState(null)
  const [budgetToDelete, setBudgetToDelete] = useState(null)

  const [category, setCategory] = useState('')
  const [monthlyLimit, setMonthlyLimit] = useState('')

  const [saving, setSaving] = useState(false)
  const [deleting, setDeleting] = useState(false)

  const getConfig = () => ({
    headers: {
      Authorization: `Bearer ${sessionStorage.getItem('access_token')}`,
    },
  })

  const fetchBudgets = useCallback(async () => {
    try {
      setError('')

      const config = getConfig()

      const [budgetResponse, analysisResponse] = await Promise.all([
        axios.get(`${API_URL}/budgets`, config),
        axios.get(`${API_URL}/budgets/analysis`, config),
      ])

      const analysisMap = new Map(
        analysisResponse.data.map((item) => [
          item.category.toLowerCase(),
          item,
        ])
      )

      const combinedBudgets = budgetResponse.data.map((budget) => {
        const analysis = analysisMap.get(budget.category.toLowerCase())

        return {
          ...budget,
          actual_spending: Number(analysis?.actual_spending || 0),
          remaining: Number(
            analysis?.remaining ?? budget.monthly_limit
          ),
          over_budget: analysis?.over_budget || false,
        }
      })

      setBudgets(combinedBudgets)
    } catch (err) {
      if (err.response?.status === 401) {
        sessionStorage.removeItem('access_token')
        navigate('/login', { replace: true })
        return
      }

      setError(
        err.response?.data?.detail ||
          'Unable to load budgets.'
      )
    } finally {
      setLoading(false)
    }
  }, [navigate])

  useEffect(() => {
    fetchBudgets()
  }, [fetchBudgets])

  function resetForm() {
    setCategory('')
    setMonthlyLimit('')
    setEditingBudget(null)
    setError('')
  }

  function handleAdd() {
    resetForm()
    setShowModal(true)
  }

  function handleEdit(budget) {
    setEditingBudget(budget)
    setCategory(budget.category)
    setMonthlyLimit(String(budget.monthly_limit))
    setError('')
    setShowModal(true)
  }

  function handleCloseModal() {
    setShowModal(false)
    resetForm()
  }

  async function handleSubmit(e) {
    e.preventDefault()

    const trimmedCategory = category.trim()
    const limit = Number(monthlyLimit)

    if (trimmedCategory.length < 2) {
      setError('Category must contain at least 2 characters.')
      return
    }

    if (!monthlyLimit || !Number.isFinite(limit) || limit <= 0) {
      setError('Enter a valid monthly budget greater than zero.')
      return
    }

    const payload = {
      category: trimmedCategory,
      monthly_limit: limit,
    }

    setSaving(true)
    setError('')

    try {
      const config = getConfig()

      if (editingBudget) {
        await axios.put(
          `${API_URL}/budgets/${editingBudget.budget_id}`,
          payload,
          config
        )
      } else {
        await axios.post(
          `${API_URL}/budgets`,
          payload,
          config
        )
      }

      handleCloseModal()
      await fetchBudgets()
    } catch (err) {
      if (err.response?.status === 401) {
        sessionStorage.removeItem('access_token')
        navigate('/login', { replace: true })
        return
      }

      setError(
        err.response?.data?.detail ||
          'Unable to save budget.'
      )
    } finally {
      setSaving(false)
    }
  }

  async function confirmDelete() {
    if (!budgetToDelete) return

    setDeleting(true)
    setError('')

    try {
      await axios.delete(
        `${API_URL}/budgets/${budgetToDelete.budget_id}`,
        getConfig()
      )

      setBudgetToDelete(null)
      await fetchBudgets()
    } catch (err) {
      if (err.response?.status === 401) {
        sessionStorage.removeItem('access_token')
        navigate('/login', { replace: true })
        return
      }

      setError(
        err.response?.data?.detail ||
          'Unable to delete budget.'
      )
    } finally {
      setDeleting(false)
    }
  }

  const totalLimit = budgets.reduce(
    (total, budget) => total + Number(budget.monthly_limit),
    0
  )

  const totalSpending = budgets.reduce(
    (total, budget) => total + budget.actual_spending,
    0
  )

  const totalRemaining = totalLimit - totalSpending

  return (
    <div className="budgets-page">
      <div className="page-header">
        <div></div>

        <button
          className="primary-button"
          onClick={handleAdd}
          type="button"
        >
          + Create Budget
        </button>
      </div>

      {error && !showModal && (
        <p className="auth-error">{error}</p>
      )}

      {!loading && !error && (
        <section className="budget-summary-grid">
          <div className="summary-card">
            <div className="card-heading">
              <span>Total Budget</span>
              <span className="card-icon balance-icon">₦</span>
            </div>

            <h2>{formatCurrency(totalLimit)}</h2>
            <p className="card-description">
              Your combined monthly limits
            </p>
          </div>

          <div className="summary-card">
            <div className="card-heading">
              <span>Total Spent</span>
              <span className="card-icon expense-icon">↘</span>
            </div>

            <h2>{formatCurrency(totalSpending)}</h2>
            <p className="card-description">
              Your spending this month
            </p>
          </div>

          <div className="summary-card">
            <div className="card-heading">
              <span>Remaining Budget</span>
              <span className="card-icon savings-icon">₦</span>
            </div>

            <h2>{formatCurrency(totalRemaining)}</h2>
            <p className="card-description">
              Available across all budgets
            </p>
          </div>
        </section>
      )}

      <section className="budgets-list-section">
        <div className="panel-heading">
          <div>
            <h3>Budget Categories</h3>
            <p>Your monthly spending limits and progress</p>
          </div>
        </div>

        {loading ? (
          <p>Loading your budgets...</p>
        ) : budgets.length === 0 ? (
          <div className="empty-budgets">
            <h3>No budgets yet</h3>
            <p>Create your first budget to start tracking your spending.</p>

            <button
              className="primary-button"
              onClick={handleAdd}
              type="button"
            >
              Create Your First Budget
            </button>
          </div>
        ) : (
          <div className="budgets-grid">
            {budgets.map((budget) => {
              const percentage =
                budget.monthly_limit > 0
                  ? (budget.actual_spending /
                      Number(budget.monthly_limit)) * 100
                  : 0

              const progressWidth = Math.min(percentage, 100)

              return (
                <div
                  className="budget-card"
                  key={budget.budget_id}
                >
                  <div className="budget-card-header">
                    <div>
                      <h3>{budget.category}</h3>
                      <p>Monthly spending limit</p>
                    </div>

                    <div className="budget-actions">
                      <button
                        className="edit-button"
                        onClick={() => handleEdit(budget)}
                        type="button"
                      >
                        Edit
                      </button>

                      <button
                        className="delete-button"
                        onClick={() => setBudgetToDelete(budget)}
                        type="button"
                      >
                        Delete
                      </button>
                    </div>
                  </div>

                  <div className="budget-card-amount">
                    <h2>{formatCurrency(budget.actual_spending)}</h2>
                    <span>
                      of {formatCurrency(budget.monthly_limit)}
                    </span>
                  </div>

                  <div className="budget-progress-track">
                    <div
                      className={`budget-progress-fill ${
                        budget.over_budget ? 'over-budget' : ''
                      }`}
                      style={{ width: `${progressWidth}%` }}
                    />
                  </div>

                  <div className="budget-card-footer">
                    <span>{percentage.toFixed(1)}% used</span>

                    <span
                      className={
                        budget.over_budget ? 'over-budget-text' : ''
                      }
                    >
                      {budget.over_budget
                        ? `${formatCurrency(Math.abs(budget.remaining))} over budget`
                        : `${formatCurrency(budget.remaining)} remaining`}
                    </span>
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </section>

      {showModal && (
        <div className="modal-overlay">
          <div className="transaction-modal">
            <div className="modal-header">
              <div>
                <h2>
                  {editingBudget ? 'Edit Budget' : 'Create Budget'}
                </h2>

                <p>
                  {editingBudget
                    ? 'Update your budget details.'
                    : 'Set a monthly spending limit for a category.'}
                </p>
              </div>

              <button
                className="modal-close"
                onClick={handleCloseModal}
                type="button"
              >
                ×
              </button>
            </div>

            {error && (
              <p className="auth-error">{error}</p>
            )}

            <form onSubmit={handleSubmit}>
              <div className="form-group">
                <label htmlFor="budget-category">
                  Category
                </label>

                <input
                  id="budget-category"
                  type="text"
                  placeholder="e.g. Transportation"
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                  required
                  minLength={2}
                  maxLength={50}
                />
              </div>

              <div className="form-group">
                <label htmlFor="monthly-limit">
                  Monthly Limit (₦)
                </label>

                <input
                  id="monthly-limit"
                  type="number"
                  placeholder="e.g. 15000"
                  value={monthlyLimit}
                  onChange={(e) => setMonthlyLimit(e.target.value)}
                  min="0.01"
                  step="0.01"
                  required
                />
              </div>

              <div className="modal-actions">
                <button
                  className="cancel-button"
                  onClick={handleCloseModal}
                  type="button"
                >
                  Cancel
                </button>

                <button
                  className="primary-button"
                  type="submit"
                  disabled={saving}
                >
                  {saving
                    ? 'Saving...'
                    : editingBudget
                      ? 'Save Changes'
                      : 'Create Budget'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {budgetToDelete && (
        <div className="modal-overlay">
          <div className="transaction-modal delete-modal">
            <div className="modal-header">
              <div>
                <h2>Delete Budget?</h2>
                <p>
                  Are you sure you want to delete the{' '}
                  <strong>{budgetToDelete.category}</strong> budget?
                  This action cannot be undone.
                </p>
              </div>
            </div>

            <div className="modal-actions">
              <button
                className="cancel-button"
                onClick={() => setBudgetToDelete(null)}
                type="button"
                disabled={deleting}
              >
                Cancel
              </button>

              <button
                className="delete-confirm-button"
                onClick={confirmDelete}
                type="button"
                disabled={deleting}
              >
                {deleting ? 'Deleting...' : 'Yes, Delete'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default Budgets