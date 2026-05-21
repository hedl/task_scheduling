import React, { useState, useEffect } from 'react'
import { useNavigate, Link, useParams } from 'react-router-dom'
import { getTask, updateTask } from '../services/api'

const CRON_PRESETS = [
  { label: '每分钟', value: '* * * * *', desc: '每小时的第 0 分钟执行' },
  { label: '每 5 分钟', value: '*/5 * * * *', desc: '每 5 分钟执行一次' },
  { label: '每 15 分钟', value: '*/15 * * * *', desc: '每 15 分钟执行一次' },
  { label: '每小时', value: '0 * * * *', desc: '每小时的整点执行' },
  { label: '每 2 小时', value: '0 */2 * * *', desc: '每 2 小时执行一次' },
  { label: '每天午夜', value: '0 0 * * *', desc: '每天 00:00 执行' },
  { label: '每天 9:00', value: '0 9 * * *', desc: '每天上午 9:00 执行' },
  { label: '每天 18:00', value: '0 18 * * *', desc: '每天下午 6:00 执行' },
  { label: '每周一 9:00', value: '0 9 * * 1', desc: '每周一上午 9:00 执行' },
  { label: '工作日 9:00', value: '0 9 * * 1-5', desc: '周一至周五上午 9:00 执行' },
  { label: '每月 1 号', value: '0 0 1 * *', desc: '每月 1 号午夜执行' },
  { label: '每周日午夜', value: '0 0 * * 0', desc: '每周日午夜执行' },
]

function CronHelper({ expression }) {
  if (!expression) return null

  const parts = expression.trim().split(/\s+/)
  if (parts.length !== 5) {
    return <p style={{color: '#dc2626', fontSize: '12px'}}>无效的 Cron 表达式（需要 5 个字段）</p>
  }

  const [minute, hour, day, month, week] = parts

  const getMinuteDesc = () => {
    if (minute === '*') return '每分钟'
    if (minute.startsWith('*/')) return `每 ${minute.slice(2)} 分钟`
    return `第 ${minute} 分钟`
  }

  const getHourDesc = () => {
    if (hour === '*') return '每小时'
    if (hour.startsWith('*/')) return `每 ${hour.slice(2)} 小时`
    return `第 ${hour} 小时`
  }

  const getDayDesc = () => {
    if (day === '*') return ''
    return `、每月第 ${day} 天`
  }

  const getMonthDesc = () => {
    if (month === '*') return ''
    return `、第 ${month} 月`
  }

  const getWeekDesc = () => {
    if (week === '*') return ''
    const weekNames = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
    return `、每周${weekNames[parseInt(week)] || '第 ' + week + ' 天'}`
  }

  return (
    <div style={{
      marginTop: '8px',
      padding: '10px',
      background: '#f0f9ff',
      borderRadius: '6px',
      fontSize: '13px',
      color: '#0369a1'
    }}>
      <strong>执行时间：</strong>
      {getMinuteDesc()}
      {minute !== '*' || minute.startsWith('*/') ? '、' : ' '}
      {getHourDesc()}
      {getDayDesc()}
      {getMonthDesc()}
      {getWeekDesc()}
    </div>
  )
}

function EditTask() {
  const { taskId } = useParams()
  const navigate = useNavigate()
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)
  const [showPresets, setShowPresets] = useState(false)
  const [form, setForm] = useState({
    name: '',
    description: '',
    schedule: '',
    command: '',
    max_retries: 3,
    enabled: true,
  })

  useEffect(() => {
    const fetchTask = async () => {
      try {
        const task = await getTask(taskId)
        setForm({
          name: task.name || '',
          description: task.description || '',
          schedule: task.schedule || '* * * * *',
          command: task.command || '',
          max_retries: task.max_retries || 3,
          enabled: task.enabled !== undefined ? task.enabled : true,
        })
      } catch (err) {
        setError(err.message)
      } finally {
        setLoading(false)
      }
    }
    fetchTask()
  }, [taskId])

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target
    setForm(prev => ({ ...prev, [name]: type === 'checkbox' ? checked : value }))
  }

  const handlePresetSelect = (value) => {
    setForm(prev => ({ ...prev, schedule: value }))
    setShowPresets(false)
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSubmitting(true)
    setError(null)

    try {
      const taskData = {
        name: form.name,
        description: form.description || null,
        schedule: form.schedule || null,
        command: form.command,
        max_retries: parseInt(form.max_retries) || 3,
        enabled: form.enabled,
      }

      await updateTask(taskId, taskData)
      navigate('/')
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) {
    return <div className="loading">加载中...</div>
  }

  return (
    <div>
      <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px'}}>
        <h2>编辑任务</h2>
        <Link to="/" className="btn btn-secondary">返回列表</Link>
      </div>

      <div className="card">
        <form onSubmit={handleSubmit}>
          {error && (
            <div style={{padding: '10px', background: '#fee2e2', color: '#dc2626', borderRadius: '6px', marginBottom: '15px'}}>
              {error}
            </div>
          )}

          <div className="form-group">
            <label>任务名称 *</label>
            <input
              type="text"
              name="name"
              value={form.name}
              onChange={handleChange}
              required
              placeholder="例如：每日备份数据库"
            />
          </div>

          <div className="form-group">
            <label>执行命令 *</label>
            <input
              type="text"
              name="command"
              value={form.command}
              onChange={handleChange}
              required
              placeholder="例如：python scripts/backup.py"
            />
          </div>

          <div className="form-group">
            <label>
              Cron 表达式 *
              <button
                type="button"
                onClick={() => setShowPresets(!showPresets)}
                style={{
                  marginLeft: '10px',
                  padding: '3px 10px',
                  fontSize: '12px',
                  background: '#e5e7eb',
                  border: 'none',
                  borderRadius: '4px',
                  cursor: 'pointer'
                }}
              >
                {showPresets ? '收起预设' : '常用预设'}
              </button>
            </label>

            {showPresets && (
              <div style={{
                marginTop: '10px',
                padding: '10px',
                background: '#f9fafb',
                borderRadius: '6px',
                border: '1px solid #e5e7eb'
              }}>
                <table style={{width: '100%', fontSize: '13px', borderCollapse: 'collapse'}}>
                  <thead>
                    <tr style={{textAlign: 'left', color: '#6b7280'}}>
                      <th style={{padding: '5px 8px'}}>预设</th>
                      <th style={{padding: '5px 8px'}}>表达式</th>
                      <th style={{padding: '5px 8px'}}>说明</th>
                      <th style={{padding: '5px 8px', width: '60px'}}>操作</th>
                    </tr>
                  </thead>
                  <tbody>
                    {CRON_PRESETS.map((preset) => (
                      <tr key={preset.value} style={{borderBottom: '1px solid #e5e7eb'}}>
                        <td style={{padding: '8px'}}><strong>{preset.label}</strong></td>
                        <td style={{padding: '8px', fontFamily: 'monospace', color: '#7c3aed'}}>{preset.value}</td>
                        <td style={{padding: '8px', color: '#6b7280'}}>{preset.desc}</td>
                        <td style={{padding: '8px'}}>
                          <button
                            type="button"
                            className="btn btn-primary btn-sm"
                            onClick={() => handlePresetSelect(preset.value)}
                          >
                            使用
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            <div style={{marginTop: '10px', display: 'flex', gap: '10px'}}>
              <input
                type="text"
                name="schedule"
                value={form.schedule}
                onChange={handleChange}
                required
                placeholder="* * * * *"
                style={{flex: 1, fontFamily: 'monospace'}}
              />
            </div>

            <CronHelper expression={form.schedule} />

            <small style={{color: '#6b7280', fontSize: '12px', display: 'block', marginTop: '5px'}}>
              格式：分(0-59) 时(0-23) 日(1-31) 月(1-12) 周(0-6, 0=周日)
            </small>
          </div>

          <div className="form-group">
            <label>描述</label>
            <textarea
              name="description"
              value={form.description}
              onChange={handleChange}
              rows={3}
              placeholder="任务的详细描述（可选）"
            />
          </div>

          <div className="form-group">
            <label>最大重试次数</label>
            <input
              type="number"
              name="max_retries"
              value={form.max_retries}
              onChange={handleChange}
              min="0"
              max="10"
            />
          </div>

          <div className="form-group">
            <label style={{display: 'flex', alignItems: 'center', gap: '10px'}}>
              <input
                type="checkbox"
                name="enabled"
                checked={form.enabled}
                onChange={handleChange}
              />
              启用任务（开启后定时任务才会执行）
            </label>
          </div>

          <div className="modal-actions">
            <Link to="/" className="btn btn-secondary">取消</Link>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? '保存中...' : '保存修改'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

export default EditTask