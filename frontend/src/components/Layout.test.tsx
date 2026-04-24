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

    expect(screen.getByText('Dashboard')).toBeInTheDocument()
    expect(screen.getByText('Projects')).toBeInTheDocument()
    expect(screen.getByText('Datasets')).toBeInTheDocument()
    expect(screen.getByText('Evaluations')).toBeInTheDocument()
    expect(screen.queryByText('Admin')).not.toBeInTheDocument()
  })

  it('shows admin navigation item for platform admins', () => {
    render(
      <MemoryRouter>
        <Layout user={{ email: 'admin@example.com', role: 'platform_admin' }} onLogout={() => {}}>
          <div>content</div>
        </Layout>
      </MemoryRouter>,
    )

    expect(screen.getByText('Admin')).toBeInTheDocument()
  })
})
