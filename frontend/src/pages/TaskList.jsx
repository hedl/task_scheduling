import React, { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { getTasks, getAllTasks, deleteTask, runTask, updateTask } from '../services/api'

function TaskList() {
  const [tasks, setTasks] = useState([])
  const [invalidTasks, setInvalidTasks] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [toast, setToast] = useState(null)
  const [showAll, setShowAll] = useState(false)

  const showToast = (message, type = 'info') => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 3000)
  }

  const fetchTasks = async (isInitial = false) => {
    try {
      if (isInitial) setLoading(true)
      if (showAll) {
        const data = await getAllTasks()
        setTasks(data.valid_tasks || [])
        setInvalidTasks(data.invalid_tasks || [])
      } else {
        const data = await getTasks()
        setTasks(data)
        setInvalidTasks([])
      }
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      if (isInitial) setLoading(false)
    }
  }

  useEffect(() => {
    fetchTasks(true)
  }, [showAll])

  useEffect(() => {
    if (!showAll) {
      const interval = setInterval(() => fetchTasks(false), 5000)
      return () => clearInterval(interval)
    }
  }, [showAll])

  const handleDelete = async (taskId) => {
    if (!confirm('确定要删除这个任务吗？')) return
    try {
      await deleteTask(taskId)
      showToast('任务已删除', 'success')
      fetchTasks(false)
    } catch (err) {
      showToast(err.message, 'error')
    }
  }

  const handleRun = async (taskId) => {
    try {
      await runTask(taskId)
      showToast('任务已开始执行', 'success')
      fetchTasks(false)
    } catch (err) {
      showToast(err.message, 'error')
    }
  }

  const handleToggleEnabled = async (task) => {
    try {
      await updateTask(task.id, { enabled: !task.enabled })
      showToast(task.enabled ? '任务已禁用' : '任务已启用', 'success')
      fetchTasks(false)
    } catch (err) {
      showToast(err.message, 'error')
    }
  }

  const getStatusLabel = (status) => {
    const map = {
      pending: '等待中',
      running: '执行中',
      completed: '已完成',
      failed: '失败'
    }
    return map[status] || status
  }

  const getStatusClass = (status) => {
    const map = {
      pending: 'pending',
      running: 'running',
      completed: 'completed',
      failed: 'failed'
    }
    return map[status] || 'pending'
  }

  const getTypeLabel = (type) => {
    return type === 'scheduled' ? '定时' : '异步'
  }

  const formatDate = (dateStr) => {
    if (!dateStr) return '-'
    return new Date(dateStr).toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai' })
  }

  if (loading) {
    return <div className="loading">加载中...</div>
  }

  if (error) {
    return <div className="card"><p style={{color: '#ef4444'}}>错误: {error}</p></div>
  }

  return (
    <div>
      <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px'}}>
        <h2>
          任务列表 ({tasks.length})
          {showAll && invalidTasks.length > 0 && (
            <span style={{fontSize: '14px', color: '#9ca3af', fontWeight: 'normal'}}>
              {' '}+ {invalidTasks.length} 个无效任务
            </span>
          )}
        </h2>
        <div style={{display: 'flex', gap: '10px', alignItems: 'center'}}>
          <label style={{display: 'flex', alignItems: 'center', gap: '5px', fontSize: '14px', cursor: 'pointer'}}>
            <input
              type="checkbox"
              checked={showAll}
              onChange={(e) => setShowAll(e.target.checked)}
            />
            显示全部任务
          </label>
          <Link to="/create" className="btn btn-primary">+ 创建任务</Link>
        </div>
      </div>

      {tasks.length === 0 && invalidTasks.length === 0 ? (
        <div className="empty-state">
          <h3>暂无任务</h3>
          <p>点击上方按钮创建第一个任务</p>
        </div>
      ) : (
        <>
          {/* 有效任务列表 */}
          {tasks.length > 0 && (
            <div className="task-list" style={{marginBottom: invalidTasks.length > 0 ? '30px' : 0}}>
              {tasks.map(task => (
                <div key={task.id} className="task-item">
                  <div className="task-info">
                    <h3>{task.name}</h3>
                    <p>{task.command}</p>
                    {task.schedule && <p style={{fontSize: '12px', color: '#9ca3af', marginTop: '3px'}}>调度: {task.schedule}</p>}
                    <p style={{fontSize: '11px', color: '#9ca3af', marginTop: '3px'}}>
                      上次运行: {formatDate(task.last_run_at)} | 创建: {formatDate(task.created_at)}
                    </p>
                  </div>
                  <div className="task-meta">
                    <span className={`task-type ${task.task_type}`}>{getTypeLabel(task.task_type)}</span>
                    {!task.enabled ? (
                      <span style={{padding: '3px 8px', borderRadius: '4px', fontSize: '12px', background: '#fee2e2', color: '#dc2626'}}>已禁用</span>
                    ) : (
                      <>
                        <span className={`task-status ${getStatusClass(task.status)}`}>{getStatusLabel(task.status)}</span>
                      </>
                    )}
                    <div className="task-actions">
                      <button
                        className={`btn btn-sm ${task.enabled ? 'btn-secondary' : 'btn-success'}`}
                        onClick={() => handleToggleEnabled(task)}
                        style={task.enabled ? {} : {background: '#22c55e', color: 'white'}}
                      >
                        {task.enabled ? '禁用' : '启用'}
                      </button>
                      <button className="btn btn-success btn-sm" onClick={() => handleRun(task.id)}>执行</button>
                      <Link to={`/detail/${task.id}`} className="btn btn-secondary btn-sm">详情</Link>
                      <Link to={`/edit/${task.id}`} className="btn btn-secondary btn-sm">编辑</Link>
                      <button className="btn btn-danger btn-sm" onClick={() => handleDelete(task.id)}>删除</button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* 无效任务列表 */}
          {invalidTasks.length > 0 && (
            <div>
              <h3 style={{marginBottom: '15px', color: '#dc2626'}}>无效任务（无法识别的任务类型）</h3>
              <div className="task-list">
                {invalidTasks.map(task => (
                  <div key={task.id} className="task-item" style={{borderLeft: '3px solid #dc2626', opacity: 0.8}}>
                    <div className="task-info">
                      <h3>{task.name || '未命名'}</h3>
                      <p>{task.command || '无命令'}</p>
                      <p style={{fontSize: '12px', color: '#dc2626', marginTop: '3px'}}>
                        类型: {task.task_type} | {task.message || '未知错误'}
                      </p>
                    </div>
                    <div className="task-meta">
                      <span className="task-status failed">无效</span>
                      <div className="task-actions">
                        <button className="btn btn-danger btn-sm" onClick={() => handleDelete(task.id)}>删除</button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}

      {toast && <div className={`toast ${toast.type}`}>{toast.message}</div>}
    </div>
  )
}

export default TaskList