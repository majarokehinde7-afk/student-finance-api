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

function formatDate(date) {
  if (!date) return '—'

  return new Date(date).toLocaleDateString('en-NG', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
}

function Transactions() {
  const navigate = useNavigate()

  const [activeFilter, setActiveFilter] = useState('all')
  const [showModal, setShowModal] = useState(false)
  const [editingTransaction, setEditingTransaction] = useState(null)
  const [transactionToDelete, setTransactionToDelete] = useState(null)

  const [transactionType, setTransactionType] = useState('expense')
  const [amount, setAmount] = useState('')
  const [category, setCategory] = useState('')
  const [description, setDescription] = useState('')
  const [date, setDate] = useState(
    new Date().toISOString().split('T')[0]
  )

  const [transactions, setTransactions] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const fetchTransactions = useCallback(async () => {
    const token = sessionStorage.getItem('access_token')

    const config = {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }

    try {
      const [incomeResponse, expenseResponse] = await Promise.all([
        axios.get(`${API_URL}/income`, config),
        axios.get(`${API_URL}/expenses`, config),
      ])

      const incomeTransactions = incomeResponse.data.map((income) => ({
        id: `income-${income.income_id}`,
        recordId: income.income_id,
        name: income.description || income.source,
        category: income.source,
        date: income.date_received,
        amount: Number(income.amount),
        type: 'income',
      }))

      const expenseTransactions = expenseResponse.data.map((expense) => ({
        id: `expense-${expense.expense_id}`,
        recordId: expense.expense_id,
        name: expense.description || expense.category,
        category: expense.category,
        date: expense.date_spent,
        amount: Number(expense.amount),
        type: 'expense',
      }))

      const allTransactions = [
        ...incomeTransactions,
        ...expenseTransactions,
      ].sort((a, b) => new Date(b.date) - new Date(a.date))

      setTransactions(allTransactions)
      setError('')
    } catch (err) {
      if (err.response?.status === 401) {
        sessionStorage.removeItem('access_token')
        navigate('/login', { replace: true })
        return
      }

      setError(
        err.response?.data?.detail ||
          'Unable to load transactions.'
      )
    } finally {
      setLoading(false)
    }
  }, [navigate])

  useEffect(() => {
    fetchTransactions()
  }, [fetchTransactions])

  function resetForm() {
    setEditingTransaction(null)
    setTransactionType('expense')
    setAmount('')
    setCategory('')
    setDescription('')
    setDate(new Date().toISOString().split('T')[0])
    setError('')
  }

  function handleAdd() {
    resetForm()
    setShowModal(true)
  }

  function handleCloseModal() {
    setShowModal(false)
    resetForm()
  }

  function handleEdit(transaction) {
    setEditingTransaction(transaction)
    setTransactionType(transaction.type)
    setAmount(String(transaction.amount))
    setCategory(transaction.category)

    setDescription(
      transaction.name === transaction.category
        ? ''
        : transaction.name
    )

    setDate(
      transaction.date
        ? transaction.date.split('T')[0]
        : new Date().toISOString().split('T')[0]
    )

    setError('')
    setShowModal(true)
  }

  function handleDelete(transaction) {
    setTransactionToDelete(transaction)
  }

  async function confirmDelete() {
    if (!transactionToDelete) return

    const token = sessionStorage.getItem('access_token')

    const config = {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }

    const endpoint =
      transactionToDelete.type === 'income'
        ? `${API_URL}/income`
        : `${API_URL}/expenses`

    try {
      await axios.delete(
        `${endpoint}/${transactionToDelete.recordId}`,
        config
      )

      setTransactionToDelete(null)
      setError('')
      await fetchTransactions()
    } catch (err) {
      if (err.response?.status === 401) {
        sessionStorage.removeItem('access_token')
        navigate('/login', { replace: true })
        return
      }

      setError(
        err.response?.data?.detail ||
          'Unable to delete transaction.'
      )
    }
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')

    if (!amount || Number(amount) <= 0) {
      setError('Enter a valid amount.')
      return
    }

    if (category.trim().length < 2) {
      setError('Category or source must contain at least 2 characters.')
      return
    }

    const token = sessionStorage.getItem('access_token')

    const config = {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }

    const payload = {
      amount: Number(amount),
      description: description.trim() || null,
    }

    const endpoint =
      transactionType === 'income'
        ? `${API_URL}/income`
        : `${API_URL}/expenses`

    if (transactionType === 'income') {
      payload.source = category.trim()
    } else {
      payload.category = category.trim()
    }

    try {
      if (editingTransaction) {
        await axios.put(
          `${endpoint}/${editingTransaction.recordId}`,
          payload,
          config
        )
      } else {
        await axios.post(endpoint, payload, config)
      }

      setShowModal(false)
      resetForm()
      await fetchTransactions()
    } catch (err) {
      if (err.response?.status === 401) {
        sessionStorage.removeItem('access_token')
        navigate('/login', { replace: true })
        return
      }

      setError(
        err.response?.data?.detail ||
          'Unable to save transaction.'
      )
    }
  }

  const filteredTransactions =
    activeFilter === 'all'
      ? transactions
      : transactions.filter(
          (transaction) => transaction.type === activeFilter
        )

  return (
    <div className="transactions-page">
      <div className="page-header">
        <div></div>

        <button
          className="primary-button"
          onClick={handleAdd}
        >
          + Add Transaction
        </button>
      </div>

      <div className="transaction-filters">
        <button
          className={activeFilter === 'all' ? 'active' : ''}
          onClick={() => setActiveFilter('all')}
        >
          All
        </button>

        <button
          className={activeFilter === 'income' ? 'active' : ''}
          onClick={() => setActiveFilter('income')}
        >
          Income
        </button>

        <button
          className={activeFilter === 'expense' ? 'active' : ''}
          onClick={() => setActiveFilter('expense')}
        >
          Expenses
        </button>
      </div>

      <div className="transactions-table-container">
        {loading && <p>Loading transactions...</p>}

        {error && <p className="auth-error">{error}</p>}

        {!loading && !error && (
          <table>
            <thead>
              <tr>
                <th>DESCRIPTION</th>
                <th>CATEGORY</th>
                <th>DATE</th>
                <th>TYPE</th>
                <th>AMOUNT</th>
                <th>ACTIONS</th>
              </tr>
            </thead>

            <tbody>
              {filteredTransactions.length === 0 ? (
                <tr>
                  <td colSpan="6">No transactions found.</td>
                </tr>
              ) : (
                filteredTransactions.map((transaction) => (
                  <tr key={transaction.id}>
                    <td>{transaction.name}</td>

                    <td>
                      <span className="category-badge">
                        {transaction.category}
                      </span>
                    </td>

                    <td>{formatDate(transaction.date)}</td>

                    <td>
                      {transaction.type === 'income'
                        ? 'Income'
                        : 'Expense'}
                    </td>

                    <td className={transaction.type}>
                      {transaction.type === 'income' ? '+' : '-'}
                      {formatCurrency(transaction.amount)}
                    </td>

                    <td>
                      <button
                        type="button"
                        className="edit-button"
                        onClick={() => handleEdit(transaction)}
                      >
                        Edit
                      </button>

                      <button
                        type="button"
                        className="delete-button"
                        onClick={() => handleDelete(transaction)}
                      >
                        Delete
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        )}
      </div>

      {showModal && (
        <div className="modal-overlay">
          <div className="transaction-modal">
            <div className="modal-header">
              <div>
                <h2>
                  {editingTransaction
                    ? 'Edit Transaction'
                    : 'Add Transaction'}
                </h2>

                <p>
                  {editingTransaction
                    ? 'Update the details of this transaction.'
                    : 'Enter the details of your transaction.'}
                </p>
              </div>

              <button
                type="button"
                className="modal-close"
                onClick={handleCloseModal}
              >
                ×
              </button>
            </div>

            <form onSubmit={handleSubmit}>
              {error && <p className="auth-error">{error}</p>}

              <div className="form-group">
                <label>Transaction Type</label>

                <select
                  value={transactionType}
                  onChange={(e) => setTransactionType(e.target.value)}
                  disabled={!!editingTransaction}
                >
                  <option value="income">Income</option>
                  <option value="expense">Expense</option>
                </select>
              </div>

              <div className="form-group">
                <label>Amount (₦)</label>

                <input
                  type="number"
                  placeholder="e.g. 15000"
                  min="0"
                  step="0.01"
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label>Category / Source</label>

                <input
                  type="text"
                  placeholder="e.g. Transportation or Allowance"
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label>Description (Optional)</label>

                <input
                  type="text"
                  placeholder="Enter a description"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label>Date</label>

                <input
                  type="date"
                  value={date}
                  onChange={(e) => setDate(e.target.value)}
                />
              </div>

              <div className="modal-actions">
                <button
                  type="button"
                  className="cancel-button"
                  onClick={handleCloseModal}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="primary-button"
                >
                  {editingTransaction
                    ? 'Update Transaction'
                    : 'Save Transaction'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {transactionToDelete && (
        <div className="modal-overlay">
          <div className="transaction-modal delete-modal">
            <div className="modal-header">
              <div>
                <h2>Delete Transaction?</h2>

                <p>
                  Are you sure you want to delete this transaction?
                  This action cannot be undone.
                </p>
              </div>
            </div>

            <div className="modal-actions">
              <button
                type="button"
                className="cancel-button"
                onClick={() => setTransactionToDelete(null)}
              >
                Cancel
              </button>

              <button
                type="button"
                className="delete-confirm-button"
                onClick={confirmDelete}
              >
                Yes, Delete
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default Transactions