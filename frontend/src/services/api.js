const API_BASE = '/tasks'

export async function getTasks() {
  const res = await fetch(API_BASE)
  if (!res.ok) throw new Error('Failed to fetch tasks')
  return res.json()
}

export async function getAllTasks() {
  const res = await fetch(`${API_BASE}/all`)
  if (!res.ok) throw new Error('Failed to fetch all tasks')
  return res.json()
}

export async function getTask(taskId) {
  const res = await fetch(`${API_BASE}/${taskId}`)
  if (!res.ok) throw new Error('Failed to fetch task')
  return res.json()
}

export async function createTask(taskData) {
  const res = await fetch(API_BASE, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(taskData),
  })
  if (!res.ok) {
    const error = await res.json()
    throw new Error(error.detail || 'Failed to create task')
  }
  return res.json()
}

export async function updateTask(taskId, taskData) {
  const res = await fetch(`${API_BASE}/${taskId}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(taskData),
  })
  if (!res.ok) {
    const error = await res.json()
    throw new Error(error.detail || 'Failed to update task')
  }
  return res.json()
}

export async function deleteTask(taskId) {
  const res = await fetch(`${API_BASE}/${taskId}`, {
    method: 'DELETE',
  })
  if (!res.ok) throw new Error('Failed to delete task')
}

export async function runTask(taskId) {
  const res = await fetch(`${API_BASE}/${taskId}/run`, {
    method: 'POST',
  })
  if (!res.ok) throw new Error('Failed to run task')
  return res.json()
}

export async function checkHealth() {
  const res = await fetch('/health')
  return res.json()
}

// Execution history
export async function getExecutions(limit = 100) {
  const res = await fetch(`${API_BASE}/executions?limit=${limit}`)
  if (!res.ok) throw new Error('Failed to fetch executions')
  return res.json()
}

export async function getTaskExecutions(taskId, page = 1, pageSize = 10) {
  const res = await fetch(`${API_BASE}/${taskId}/executions?page=${page}&page_size=${pageSize}`)
  if (!res.ok) throw new Error('Failed to fetch task executions')
  return res.json()
}

export async function getStats(taskId = null) {
  const url = taskId ? `${API_BASE}/${taskId}/stats` : `${API_BASE}/stats`
  const res = await fetch(url)
  if (!res.ok) throw new Error('Failed to fetch stats')
  return res.json()
}