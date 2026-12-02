import './App.css'
import { useEffect, useState } from 'react'

import {
  Routes,
  Route,
  Navigate,
  Link,
  useNavigate,
} from 'react-router-dom'

import axios from 'axios'
import Login from './pages/Login.jsx'
import Register from './pages/Register.jsx'
import Transactions from './pages/Transactions.jsx'
import Budgets from './pages/Budgets.jsx'
import Profile from './pages/Profile.jsx'
import DashboardLayout from './DashboardLayout.jsx'

const API_URL = 'http://127.0.0.1:8000'

function formatCurrency(amount) {
  return `₦${Number(amount || 0).toLocaleString('en-NG', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`
}

function formatDate(date) {
  if (!date) return '—'

  return new Date(date).toLocaleDateString('en-NG', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
}

function Dashboard() {
  const navigate = useNavigate()

  const [dashboardData, setDashboardData] = useState(null)
  const [monthlyData, setMonthlyData] = useState([])
  const [budgetData, setBudgetData] = useState([])
  const [incomeData, setIncomeData] = useState([])
  const [expenseData, setExpenseData] = useState([])

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    async function fetchDashboardData() {
      const token = sessionStorage.getItem('access_token')

      try {
        const config = {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }

        const [
          dashboard,
          monthly,
          budgets,
          incomes,
          expenses,
        ] = await Promise.all([
          axios.get(`${API_URL}/dashboard`, config),
          axios.get(`${API_URL}/dashboard/monthly-summary`, config),
          axios.get(`${API_URL}/budgets/analysis`, config),
          axios.get(`${API_URL}/income`, config),
          axios.get(`${API_URL}/expenses`, config),
        ])

        setDashboardData(dashboard.data)
        setMonthlyData(monthly.data)
        setBudgetData(budgets.data)
        setIncomeData(incomes.data)
        setExpenseData(expenses.data)

      } catch (err) {
        if (err.response?.status === 401) {
          sessionStorage.removeItem('access_token')
          navigate('/login', { replace: true })
          return
        }

        setError(
          err.response?.data?.detail ||
          'Unable to load dashboard data.'
        )
      } finally {
        setLoading(false)
      }
    }

    fetchDashboardData()
  }, [navigate])

  const totalIncome = Number(dashboardData?.total_income || 0)
  const totalExpenses = Number(dashboardData?.total_expenses || 0)
  const balance = Number(dashboardData?.balance || 0)

  const savingsRate =
    totalIncome > 0
      ? ((balance / totalIncome) * 100).toFixed(1)
      : '0.0'

  const transactions = [
    ...incomeData.map((income) => ({
      id: `income-${income.income_id}`,
      name: income.description || income.source,
      category: income.source,
      date: income.date_received,
      amount: Number(income.amount),
      type: 'income',
    })),

    ...expenseData.map((expense) => ({
      id: `expense-${expense.expense_id}`,
      name: expense.description || expense.category,
      category: expense.category,
      date: expense.date_spent,
      amount: Number(expense.amount),
      type: 'expense',
    })),
  ].sort((a, b) => new Date(b.date) - new Date(a.date))

  const recentTransactions = transactions.slice(0, 5)

  const chartData = monthlyData.map((item) => ({
    month: new Date(`${item.month}-01`).toLocaleDateString(
      'en-US',
      { month: 'short' }
    ),
    income: Number(item.total_income || 0),
    expenses: Number(item.total_expenses || 0),
  }))

  const maxChartValue = Math.max(
    ...chartData.map((item) =>
      Math.max(item.income, item.expenses)
    ),
    1
  )

  return (
    <>
      {loading && (
        <p>Loading your financial data...</p>
      )}

      {error && (
        <p className="auth-error">{error}</p>
      )}

      {!loading && !error && (
        <>
          <div className="page-heading">
            <div>
              <h1>Financial Overview</h1>
              <p>Track your money and stay in control.</p>
            </div>

            <Link
              to="/transactions"
              className="primary-button"
            >
              + Add Transaction
            </Link>
          </div>

          <section className="summary-grid">
            <div className="summary-card">
              <div className="card-heading">
                <span>Total Balance</span>
                <span className="card-icon balance-icon">₦</span>
              </div>

              <h2>{formatCurrency(balance)}</h2>
              <p className="card-description">
                Your available balance
              </p>
            </div>

            <div className="summary-card">
              <div className="card-heading">
                <span>Total Income</span>
                <span className="card-icon income-icon">↗</span>
              </div>

              <h2>{formatCurrency(totalIncome)}</h2>
              <p className="card-description">Money received</p>
            </div>

            <div className="summary-card">
              <div className="card-heading">
                <span>Total Expenses</span>
                <span className="card-icon expense-icon">↘</span>
              </div>

              <h2>{formatCurrency(totalExpenses)}</h2>
              <p className="card-description">Money spent</p>
            </div>

            <div className="summary-card">
              <div className="card-heading">
                <span>Savings Rate</span>
                <span className="card-icon savings-icon">%</span>
              </div>

              <h2>{savingsRate}%</h2>
              <p className="card-description">Income saved</p>
            </div>
          </section>

          <section className="content-grid">
            <div className="panel overview-panel">
              <div className="panel-heading">
                <div>
                  <h3>Financial Overview</h3>
                  <p>Your income and expenses</p>
                </div>

                <span>This year</span>
              </div>

              <div className="chart-placeholder">
                <div className="chart-bars">
                  {chartData.map((item, index) => (
                    <div className="bar-group" key={index}>
                      <div
                        className="bar income-bar"
                        style={{
                          height: `${(item.income / maxChartValue) * 100}%`,
                        }}
                        title={`Income: ${formatCurrency(item.income)}`}
                      />

                      <div
                        className="bar expense-bar"
                        style={{
                          height: `${(item.expenses / maxChartValue) * 100}%`,
                        }}
                        title={`Expenses: ${formatCurrency(item.expenses)}`}
                      />
                    </div>
                  ))}
                </div>

                <div className="chart-labels">
                  {chartData.map((item, index) => (
                    <span key={index}>{item.month}</span>
                  ))}
                </div>
              </div>

              <div className="chart-legend">
                <span>
                  <i className="legend-income" /> Income
                </span>

                <span>
                  <i className="legend-expense" /> Expenses
                </span>
              </div>
            </div>

            <div className="panel budget-panel">
              <div className="panel-heading">
                <div>
                  <h3>Budget Overview</h3>
                  <p>Your spending limits</p>
                </div>

                <Link to="/budgets">View all</Link>
              </div>

              <div className="budget-list">
                {budgetData.length === 0 ? (
                  <p>No budgets created yet.</p>
                ) : (
                  budgetData.map((budget) => {
                    const percentage =
                      budget.monthly_limit > 0
                        ? Math.min(
                            (Number(budget.actual_spending) /
                              Number(budget.monthly_limit)) * 100,
                            100
                          )
                        : 0

                    return (
                      <div
                        className="budget-item"
                        key={budget.category}
                      >
                        <div className="budget-info">
                          <span>{budget.category}</span>

                          <span>
                            {formatCurrency(budget.actual_spending)} /
                            {' '}
                            {formatCurrency(budget.monthly_limit)}
                          </span>
                        </div>

                        <div className="progress-track">
                          <div
                            className="progress-fill"
                            style={{ width: `${percentage}%` }}
                          />
                        </div>

                        {budget.over_budget && (
                          <p className="auth-error">
                            Over budget
                          </p>
                        )}
                      </div>
                    )
                  })
                )}
              </div>
            </div>
          </section>

          <section className="panel transactions-panel">
            <div className="panel-heading">
              <div>
                <h3>Recent Transactions</h3>
                <p>
                  A summary of your latest financial activities
                </p>
              </div>

              <Link to="/transactions">
                View all transactions →
              </Link>
            </div>

            <div className="table-container">
              <table>
                <thead>
                  <tr>
                    <th>DESCRIPTION</th>
                    <th>CATEGORY</th>
                    <th>DATE</th>
                    <th>AMOUNT</th>
                  </tr>
                </thead>

                <tbody>
                  {recentTransactions.length === 0 ? (
                    <tr>
                      <td colSpan="4">
                        No transactions recorded yet.
                      </td>
                    </tr>
                  ) : (
                    recentTransactions.map((transaction) => (
                      <tr key={transaction.id}>
                        <td>{transaction.name}</td>

                        <td>
                          <span className="category-badge">
                            {transaction.category}
                          </span>
                        </td>

                        <td>{formatDate(transaction.date)}</td>

                        <td className={transaction.type}>
                          {transaction.type === 'income' ? '+' : '-'}
                          {formatCurrency(transaction.amount)}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </>
  )
}

function ProtectedRoute({ children }) {
  const token = sessionStorage.getItem('access_token')

  if (!token) {
    return <Navigate to="/login" replace />
  }

  return children
}

function App() {
  return (
    <Routes>
      <Route
        path="/"
        element={<Navigate to="/login" replace />}
      />

      <Route
        path="/login"
        element={<Login />}
      />

      <Route
        path="/register"
        element={<Register />}
      />

      <Route
        element={
          <ProtectedRoute>
            <DashboardLayout />
          </ProtectedRoute>
        }
      >
        <Route
          path="/dashboard"
          element={<Dashboard />}
        />

        <Route
          path="/transactions"
          element={<Transactions />}
        />

        <Route
          path="/budgets"
          element={<Budgets />}
        />

        <Route
          path="/profile"
          element={<Profile />}
        />
      </Route>

      <Route
        path="*"
        element={<Navigate to="/login" replace />}
      />
    </Routes>
  )
}

export default App