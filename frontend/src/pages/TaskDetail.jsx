import React, { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  Area,
  AreaChart,
  BarChart,
  Bar,
} from 'recharts'
import { getTask, getTaskExecutions, getStats } from '../services/api'

const STATUS_LABELS = {
  completed: '成功',
  failed: '失败',
  running: '运行中',
  skipped: '跳过',
  timeout: '超时',
}

const STATUS_COLORS = {
  completed: '#22c55e',
  failed: '#ef4444',
  running: '#3b82f6',
  skipped: '#9ca3af',
  timeout: '#f97316',
}

const PAGE_SIZE = 10

function TaskDetail() {
  const { taskId } = useParams()
  const [task, setTask] = useState(null)
  const [executions, setExecutions] = useState([])
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [currentPage, setCurrentPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [total, setTotal] = useState(0)

  const fetchTaskData = async (page = 1) => {
    try {
      const [taskData, execData, statsData] = await Promise.all([
        getTask(taskId),
        getTaskExecutions(taskId, page, PAGE_SIZE),
        getStats(taskId),
      ])
      setTask(taskData)
      setExecutions(execData.records || [])
      setStats(statsData)
      setTotal(execData.total || 0)
      setTotalPages(execData.total_pages || 1)
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchTaskData(1)
    const interval = setInterval(() => fetchTaskData(currentPage), 5000)
    return () => clearInterval(interval)
  }, [taskId])

  const handlePageChange = (page) => {
    if (page < 1 || page > totalPages) return
    setCurrentPage(page)
    fetchTaskData(page)
  }

  // Process executions for timeline chart
  const getTimelineData = () => {
    return executions.map((exec, index) => ({
      index: index + 1,
      time: new Date(exec.started_at).toLocaleString('zh-CN', {
        timeZone: 'Asia/Shanghai',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit'
      }),
      duration: exec.duration ? parseFloat(exec.duration.toFixed(2)) : 0,
      status: exec.status,
      statusLabel: STATUS_LABELS[exec.status] || exec.status,
    }))
  }

  // Process executions for status distribution
  const getStatusData = () => {
    const statusCounts = { completed: 0, failed: 0, skipped: 0 }
    executions.forEach(exec => {
      const status = exec.status === 'timeout' ? 'failed' : exec.status
      if (statusCounts[status] !== undefined) {
        statusCounts[status]++
      }
    })
    return [
      { name: '成功', value: statusCounts.completed, fill: STATUS_COLORS.completed },
      { name: '失败', value: statusCounts.failed, fill: STATUS_COLORS.failed },
      { name: '跳过', value: statusCounts.skipped, fill: STATUS_COLORS.skipped },
    ]
  }

  // Process executions for hourly distribution
  const getHourlyData = () => {
    const hourlyData = {}
    const now = new Date()

    for (let i = 23; i >= 0; i--) {
      const h = new Date(now.getTime() - i * 60 * 60 * 1000)
      const key = h.toISOString().slice(0, 13)
      hourlyData[key] = { hour: h.toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai', month: '2-digit', day: '2-digit', hour: '2-digit' }), completed: 0, failed: 0 }
    }

    executions.forEach(exec => {
      if (exec.started_at) {
        const execTime = new Date(exec.started_at)
        const key = execTime.toISOString().slice(0, 13)
        if (hourlyData[key]) {
          if (exec.status === 'completed') hourlyData[key].completed++
          else if (exec.status === 'failed' || exec.status === 'timeout') hourlyData[key].failed++
        }
      }
    })

    return Object.values(hourlyData)
  }

  if (loading) {
    return <div className="loading">加载中...</div>
  }

  if (error) {
    return <div className="card"><p style={{color: '#ef4444'}}>错误: {error}</p></div>
  }

  if (!task) {
    return <div className="card"><p>任务不存在</p></div>
  }

  const timelineData = getTimelineData()
  const statusData = getStatusData()
  const hourlyData = getHourlyData()

  const statCards = stats ? [
    { label: '总执行次数', value: stats.total, color: '#667eea' },
    { label: '成功', value: stats.completed, color: '#22c55e' },
    { label: '失败', value: stats.failed, color: '#ef4444' },
    { label: '平均时长', value: stats.avg_duration ? `${stats.avg_duration.toFixed(1)}s` : '-', color: '#3b82f6' },
  ] : []

  return (
    <div>
      <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px'}}>
        <div>
          <h2>{task.name}</h2>
          <p style={{color: '#6b7280', marginTop: '5px'}}>{task.command}</p>
        </div>
        <Link to="/" className="btn btn-secondary">返回</Link>
      </div>

      {/* Task Info */}
      <div className="card" style={{marginBottom: '20px'}}>
        <div style={{display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '20px'}}>
          <div>
            <div style={{fontSize: '12px', color: '#6b7280'}}>任务类型</div>
            <div style={{fontWeight: '500', marginTop: '3px'}}>{task.task_type === 'scheduled' ? '定时任务' : '异步任务'}</div>
          </div>
          <div>
            <div style={{fontSize: '12px', color: '#6b7280'}}>调度表达式</div>
            <div style={{fontWeight: '500', marginTop: '3px', fontFamily: 'monospace'}}>{task.schedule || '-'}</div>
          </div>
          <div>
            <div style={{fontSize: '12px', color: '#6b7280'}}>当前状态</div>
            <div style={{marginTop: '3px'}}>
              <span className={`task-status ${task.status}`}>{task.status === 'pending' ? '等待中' : task.status === 'running' ? '执行中' : task.status === 'completed' ? '已完成' : '失败'}</span>
            </div>
          </div>
          <div>
            <div style={{fontSize: '12px', color: '#6b7280'}}>下次执行</div>
            <div style={{fontWeight: '500', marginTop: '3px'}}>{task.next_run_at ? new Date(task.next_run_at).toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai' }) : '-'}</div>
          </div>
        </div>
      </div>

      {/* Stats Cards */}
      <div style={{display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '15px', marginBottom: '20px'}}>
        {statCards.map((stat, index) => (
          <div key={index} className="card" style={{textAlign: 'center', padding: '15px'}}>
            <div style={{fontSize: '28px', fontWeight: 'bold', color: stat.color}}>{stat.value}</div>
            <div style={{fontSize: '13px', color: '#6b7280', marginTop: '5px'}}>{stat.label}</div>
          </div>
        ))}
      </div>

      {/* Charts Row */}
      <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px', marginBottom: '20px'}}>
        {/* Hourly Trend */}
        <div className="card">
          <h3 style={{marginBottom: '15px'}}>24小时执行趋势</h3>
          {hourlyData.some(h => h.completed > 0 || h.failed > 0) ? (
            <ResponsiveContainer width="100%" height={200}>
              <AreaChart data={hourlyData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                <XAxis dataKey="hour" tick={{fontSize: 10}} stroke="#6b7280" />
                <YAxis tick={{fontSize: 10}} stroke="#6b7280" allowDecimals={false} />
                <Tooltip contentStyle={{borderRadius: '8px', border: '1px solid #e5e7eb'}} />
                <Area type="monotone" dataKey="completed" stroke="#22c55e" fill="#dcfce7" name="成功" />
                <Area type="monotone" dataKey="failed" stroke="#ef4444" fill="#fee2e2" name="失败" />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <div style={{textAlign: 'center', padding: '40px', color: '#9ca3af'}}>暂无数据</div>
          )}
        </div>

        {/* Status Distribution */}
        <div className="card">
          <h3 style={{marginBottom: '15px'}}>执行结果分布</h3>
          {statusData.some(s => s.value > 0) ? (
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={statusData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                <XAxis dataKey="name" tick={{fontSize: 11}} stroke="#6b7280" />
                <YAxis tick={{fontSize: 10}} stroke="#6b7280" allowDecimals={false} />
                <Tooltip contentStyle={{borderRadius: '8px', border: '1px solid #e5e7eb'}} />
                <Bar dataKey="value" name="次数" />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div style={{textAlign: 'center', padding: '40px', color: '#9ca3af'}}>暂无数据</div>
          )}
        </div>
      </div>

      {/* Timeline Chart */}
      <div className="card" style={{marginBottom: '20px'}}>
        <h3 style={{marginBottom: '15px'}}>执行时长趋势</h3>
        {timelineData.length > 0 ? (
          <ResponsiveContainer width="100%" height={250}>
            <LineChart data={timelineData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
              <XAxis dataKey="time" tick={{fontSize: 10}} stroke="#6b7280" />
              <YAxis tick={{fontSize: 10}} stroke="#6b7280" />
              <Tooltip
                contentStyle={{borderRadius: '8px', border: '1px solid #e5e7eb'}}
                formatter={(value, name, props) => {
                  if (name === 'duration') return [`${value}s`, '时长']
                  if (name === 'statusLabel') return [value, '状态']
                  return [value, name]
                }}
              />
              <Legend />
              <Line
                type="monotone"
                dataKey="duration"
                stroke="#667eea"
                strokeWidth={2}
                dot={{r: 4, fill: timelineData.map(d => STATUS_COLORS[d.status] || '#667eea')}}
                name="执行时长 (秒)"
              />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <div style={{textAlign: 'center', padding: '40px', color: '#9ca3af'}}>暂无执行记录</div>
        )}
      </div>

      {/* Execution History Table */}
      <div className="card">
        <h3 style={{marginBottom: '15px'}}>执行历史 (共 {total} 条)</h3>
        {executions.length > 0 ? (
          <>
            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>#</th>
                    <th>开始时间</th>
                    <th>结束时间</th>
                    <th>持续时间</th>
                    <th>状态</th>
                    <th>退出码</th>
                  </tr>
                </thead>
                <tbody>
                  {executions.map((exec, index) => (
                    <tr key={index}>
                      <td>{(currentPage - 1) * PAGE_SIZE + executions.length - index}</td>
                      <td>{exec.started_at ? new Date(exec.started_at).toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai' }) : '-'}</td>
                      <td>{exec.ended_at ? new Date(exec.ended_at).toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai' }) : '-'}</td>
                      <td>{exec.duration ? `${exec.duration.toFixed(2)}s` : '-'}</td>
                      <td>
                        <span style={{
                          padding: '3px 8px',
                          borderRadius: '4px',
                          fontSize: '12px',
                          background: STATUS_COLORS[exec.status] + '20',
                          color: STATUS_COLORS[exec.status],
                        }}>
                          {STATUS_LABELS[exec.status] || exec.status}
                        </span>
                      </td>
                      <td>{exec.exit_code !== null ? exec.exit_code : '-'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {/* Pagination */}
            {totalPages > 1 && (
              <div style={{display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '10px', marginTop: '20px'}}>
                <button
                  className="btn btn-secondary btn-sm"
                  onClick={() => handlePageChange(currentPage - 1)}
                  disabled={currentPage === 1}
                >
                  上一页
                </button>
                <span style={{fontSize: '14px', color: '#6b7280'}}>
                  第 {currentPage} / {totalPages} 页
                </span>
                <button
                  className="btn btn-secondary btn-sm"
                  onClick={() => handlePageChange(currentPage + 1)}
                  disabled={currentPage === totalPages}
                >
                  下一页
                </button>
              </div>
            )}
          </>
        ) : (
          <div style={{textAlign: 'center', padding: '40px', color: '#9ca3af'}}>暂无执行记录</div>
        )}
      </div>
    </div>
  )
}

export default TaskDetail