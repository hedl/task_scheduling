import React from 'react'
import { BrowserRouter, Routes, Route, Link, useLocation } from 'react-router-dom'
import TaskList from './pages/TaskList'
import CreateTask from './pages/CreateTask'
import EditTask from './pages/EditTask'
import TaskDetail from './pages/TaskDetail'
import Dashboard from './pages/Dashboard'
import HealthCheck from './pages/HealthCheck'
import './index.css'

function Navigation() {
  const location = useLocation()

  const isActive = (path) => location.pathname === path || (path === '/' && location.pathname.startsWith('/detail'))

  return (
    <nav style={{
      display: 'flex',
      gap: '20px',
      padding: '15px 0',
      borderBottom: '1px solid var(--border-color)',
      marginBottom: '20px',
      flexWrap: 'wrap',
      alignItems: 'center'
    }}>
      <Link to="/" style={{
        textDecoration: 'none',
        color: isActive('/') && !location.pathname.includes('/detail') ? '#667eea' : 'var(--text-secondary)',
        fontWeight: isActive('/') && !location.pathname.includes('/detail') ? '600' : '400',
        fontSize: '15px'
      }}>任务列表</Link>
      <Link to="/dashboard" style={{
        textDecoration: 'none',
        color: location.pathname === '/dashboard' ? '#667eea' : 'var(--text-secondary)',
        fontWeight: location.pathname === '/dashboard' ? '600' : '400',
        fontSize: '15px'
      }}>执行统计</Link>
      <Link to="/create" style={{
        textDecoration: 'none',
        color: location.pathname === '/create' ? '#667eea' : 'var(--text-secondary)',
        fontWeight: location.pathname === '/create' ? '600' : '400',
        fontSize: '15px'
      }}>创建任务</Link>
      <Link to="/health" style={{
        textDecoration: 'none',
        color: location.pathname === '/health' ? '#667eea' : 'var(--text-secondary)',
        fontWeight: location.pathname === '/health' ? '600' : '400',
        fontSize: '15px'
      }}>健康检查</Link>
    </nav>
  )
}

function AppContent() {
  return (
    <div className="container">
      <header className="header">
        <h1>任务调度系统</h1>
        <div className="status-bar">
          <div className="status-item">
            <div className="status-dot"></div>
            <span>系统运行中</span>
          </div>
        </div>
      </header>

      <Navigation />

      <Routes>
        <Route path="/" element={<TaskList />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/create" element={<CreateTask />} />
        <Route path="/edit/:taskId" element={<EditTask />} />
        <Route path="/detail/:taskId" element={<TaskDetail />} />
        <Route path="/health" element={<HealthCheck />} />
      </Routes>
    </div>
  )
}

function App() {
  return (
    <BrowserRouter>
      <AppContent />
    </BrowserRouter>
  )
}

export default App