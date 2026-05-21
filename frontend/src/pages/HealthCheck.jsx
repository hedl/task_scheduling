import React, { useState, useEffect } from 'react'
import { checkHealth } from '../services/api'

function HealthCheck() {
  const [health, setHealth] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchHealth = async () => {
    try {
      const data = await checkHealth()
      setHealth(data)
      setError(null)
    } catch (err) {
      setError(err.message)
      setHealth(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchHealth()
  }, [])

  if (loading) {
    return <div className="loading">检查中...</div>
  }

  return (
    <div>
      <h2 style={{marginBottom: '20px'}}>系统健康检查</h2>

      <div className="card">
        <div style={{display: 'flex', alignItems: 'center', gap: '15px', marginBottom: '20px'}}>
          <div className={`status-dot ${health?.status === 'healthy' ? '' : 'offline'}`}></div>
          <span style={{fontSize: '18px', fontWeight: '600'}}>
            {health?.status === 'healthy' ? '系统正常' : '系统异常'}
          </span>
        </div>

        {error ? (
          <div style={{padding: '15px', background: '#fee2e2', borderRadius: '8px'}}>
            <p style={{color: '#dc2626', marginBottom: '10px'}}>无法连接到后端服务</p>
            <p style={{color: '#6b7280', fontSize: '14px'}}>错误: {error}</p>
            <button className="btn btn-primary" style={{marginTop: '15px'}} onClick={fetchHealth}>
              重试
            </button>
          </div>
        ) : (
          <div>
            <table>
              <tbody>
                <tr>
                  <td style={{fontWeight: '500', width: '150px'}}>Redis 状态</td>
                  <td>
                    <span style={{color: health?.redis === 'connected' ? '#16a34a' : '#dc2626'}}>
                      {health?.redis === 'connected' ? '已连接' : '未连接'}
                    </span>
                  </td>
                </tr>
                <tr>
                  <td style={{fontWeight: '500'}}>API 版本</td>
                  <td>v0.1.0</td>
                </tr>
              </tbody>
            </table>

            <button className="btn btn-secondary" style={{marginTop: '20px'}} onClick={fetchHealth}>
              刷新状态
            </button>
          </div>
        )}
      </div>

      <div className="card" style={{marginTop: '20px'}}>
        <h3 style={{marginBottom: '15px'}}>服务地址</h3>
        <table>
          <tbody>
            <tr>
              <td style={{fontWeight: '500', width: '150px'}}>API 服务</td>
              <td>http://localhost:8000</td>
            </tr>
            <tr>
              <td style={{fontWeight: '500'}}>前端界面</td>
              <td>http://localhost:3000</td>
            </tr>
            <tr>
              <td style={{fontWeight: '500'}}>API 文档</td>
              <td>http://localhost:8000/docs</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default HealthCheck