import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import Layout from './Layout'

describe('Layout', () => {
  it('shows shared navigation items for members', () => {
    render(
      <MemoryRouter>
        <Layout user={{ email: 'member@example.com', role: 'member' }} onLogout={() => {}}>
          <div>content</div>
        </Layout>
      </MemoryRouter>,
    )

    expect(screen.getByText('仪表盘')).toBeInTheDocument()
    expect(screen.getByText('项目')).toBeInTheDocument()
    expect(screen.getByText('数据集')).toBeInTheDocument()
    expect(screen.getByText('评估任务')).toBeInTheDocument()
    expect(screen.queryByText('管理')).not.toBeInTheDocument()
  })

  it('shows admin navigation item for platform admins', () => {
    render(
      <MemoryRouter>
        <Layout user={{ email: 'admin@example.com', role: 'platform_admin' }} onLogout={() => {}}>
          <div>content</div>
        </Layout>
      </MemoryRouter>,
    )

    expect(screen.getByText('管理')).toBeInTheDocument()
  })
})
