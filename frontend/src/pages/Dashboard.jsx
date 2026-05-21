import React, { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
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
} from 'recharts'
import { getStats, getExecutions, getTasks } from '../services/api'

const STATUS_COLORS = {
  completed: '#22c55e',
  failed: '#ef4444',
  running: '#3b82f6',
  skipped: '#9ca3af',
  timeout: '#f97316',
}

const STATUS_LABELS = {
  completed: '成功',
  failed: '失败',
  running: '运行中',
  skipped: '跳过',
  timeout: '超时',
}

function Dashboard() {
  const [stats, setStats] = useState(null)
  const [executions, setExecutions] = useState([])
  const [tasks, setTasks] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [statsData, execData, tasksData] = await Promise.all([
          getStats(),
          getExecutions(50),
          getTasks(),
        ])
        setStats(statsData)
        setExecutions(execData)
        setTasks(tasksData)
        setError(null)
      } catch (err) {
        setError(err.message)
      } finally {
        setLoading(false)
      }
    }
    fetchData()
    const interval = setInterval(fetchData, 10000)
    return () => clearInterval(interval)
  }, [])

  // Process data for chart
  const getChartData = () => {
    // Group executions by hour
    const hourlyData = {}
    const now = new Date()

    // Initialize last 24 hours
    for (let i = 23; i >= 0; i--) {
      const h = new Date(now.getTime() - i * 60 * 60 * 1000)
      const key = h.toISOString().slice(0, 13) // YYYY-MM-DDTHH
      hourlyData[key] = { hour: h.toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai', month: '2-digit', day: '2-digit', hour: '2-digit' }), completed: 0, failed: 0, skipped: 0 }
    }

    // Fill in actual data
    executions.forEach(exec => {
      if (exec.started_at) {
        const execTime = new Date(exec.started_at)
        const key = execTime.toISOString().slice(0, 13)
        if (hourlyData[key]) {
          const status = exec.status === 'timeout' ? 'failed' : exec.status
          if (hourlyData[key][status] !== undefined) {
            hourlyData[key][status]++
          }
        }
      }
    })

    return Object.values(hourlyData)
  }

  const chartData = getChartData()

  // Stats cards data
  const statCards = stats ? [
    { label: '总执行次数', value: stats.total, color: '#667eea' },
    { label: '成功', value: stats.completed, color: '#22c55e' },
    { label: '失败', value: stats.failed, color: '#ef4444' },
    { label: '成功率', value: `${stats.success_rate.toFixed(1)}%`, color: '#3b82f6' },
  ] : []

  if (loading) {
    return <div className="loading">加载中...</div>
  }

  if (error) {
    return <div className="card"><p style={{color: '#ef4444'}}>错误: {error}</p></div>
  }

  return (
    <div>
      <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px'}}>
        <h2>执行统计</h2>
        <Link to="/" className="btn btn-secondary">返回任务列表</Link>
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

      {/* Chart */}
      <div className="card" style={{marginBottom: '20px'}}>
        <h3 style={{marginBottom: '15px'}}>最近 24 小时执行趋势</h3>
        {chartData.length > 0 ? (
          <ResponsiveContainer width="100%" height={300}>
            <AreaChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
              <XAxis dataKey="hour" tick={{fontSize: 11}} stroke="#6b7280" />
              <YAxis tick={{fontSize: 11}} stroke="#6b7280" allowDecimals={false} />
              <Tooltip
                contentStyle={{borderRadius: '8px', border: '1px solid #e5e7eb'}}
                labelStyle={{fontWeight: 'bold'}}
              />
              <Legend />
              <Area type="monotone" dataKey="completed" stackId="1" stroke="#22c55e" fill="#dcfce7" name="成功" />
              <Area type="monotone" dataKey="failed" stackId="2" stroke="#ef4444" fill="#fee2e2" name="失败" />
              <Area type="monotone" dataKey="skipped" stackId="3" stroke="#9ca3af" fill="#f3f4f6" name="跳过" />
            </AreaChart>
          </ResponsiveContainer>
        ) : (
          <div style={{textAlign: 'center', padding: '40px', color: '#9ca3af'}}>
            暂无执行数据
          </div>
        )}
      </div>

      {/* Recent executions */}
      <div className="card">
        <h3 style={{marginBottom: '15px'}}>最近执行记录</h3>
        {executions.length > 0 ? (
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>任务</th>
                  <th>状态</th>
                  <th>开始时间</th>
                  <th>持续时间</th>
                  <th>操作</th>
                </tr>
              </thead>
              <tbody>
                {executions.slice(0, 10).map((exec, index) => {
                  const task = tasks.find(t => t.id === exec.task_id)
                  return (
                    <tr key={index}>
                      <td>{task?.name || exec.task_id.slice(0, 8) + '...'}</td>
                      <td>
                        <span className={`task-status ${exec.status === 'completed' ? 'completed' : exec.status === 'failed' ? 'failed' : 'pending'}`}>
                          {STATUS_LABELS[exec.status] || exec.status}
                        </span>
                      </td>
                      <td>{exec.started_at ? new Date(exec.started_at).toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai' }) : '-'}</td>
                      <td>{exec.duration ? `${exec.duration.toFixed(1)}s` : '-'}</td>
                      <td>
                        <Link to={`/detail/${exec.task_id}`} className="btn btn-secondary btn-sm">详情</Link>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <div style={{textAlign: 'center', padding: '40px', color: '#9ca3af'}}>
            暂无执行记录
          </div>
        )}
      </div>
    </div>
  )
}

export default Dashboard