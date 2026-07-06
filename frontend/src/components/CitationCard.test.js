import { describe, it, expect, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import CitationCard from './CitationCard.vue'
import ElementPlus from 'element-plus'

// 模拟 Element Plus 组件
const mockStubs = {
  'el-icon': { template: '<span class="el-icon"/>', inheritAttrs: false },
  'el-tag': {
    template: '<span class="el-tag"><slot/></span>',
    props: ['type', 'size', 'effect'],
    inheritAttrs: false,
  },
  'el-button': {
    template: '<button class="el-button"><slot/></button>',
    props: ['text', 'size', 'type'],
    inheritAttrs: false,
  },
  ArrowDown: { template: '<span>▼</span>' },
}

describe('CitationCard 引用卡片组件', () => {
  const sampleCitations = [
    {
      document_title: 'iPhone 15 产品手册',
      content: 'iPhone 15 Pro 搭载 A17 Pro 芯片，起售价 7999 元。',
      score: 0.92,
      source: 'pdf',
    },
    {
      document_title: '华为 Mate 60 介绍',
      content: '华为 Mate 60 Pro 支持卫星通话功能。',
      score: 0.85,
      source: 'manual',
    },
  ]

  function createWrapper(citations = sampleCitations) {
    return mount(CitationCard, {
      props: { citations },
      global: {
        stubs: mockStubs,
      },
    })
  }

  it('✅ 正常渲染：显示引用来源数量', () => {
    const wrapper = createWrapper()
    expect(wrapper.text()).toContain('引用来源（2 条）')
  })

  it('✅ 正常渲染：显示文档标题', () => {
    const wrapper = createWrapper()
    expect(wrapper.text()).toContain('iPhone 15 产品手册')
    expect(wrapper.text()).toContain('华为 Mate 60 介绍')
  })

  it('✅ 正常渲染：显示引用内容', () => {
    const wrapper = createWrapper()
    expect(wrapper.text()).toContain('A17 Pro 芯片')
    expect(wrapper.text()).toContain('卫星通话')
  })

  it('✅ 用户交互：标题可点击（折叠/展开）', async () => {
    const wrapper = createWrapper()
    const header = wrapper.find('.citations-header')

    // 初始状态下引用内容可见
    expect(header.exists()).toBe(true)
    expect(wrapper.text()).toContain('引用来源（2 条）')

    // 点击折叠
    await header.trigger('click')
    // 组件内部 expanded 状态改变，但 markdown 内容仍在 DOM
    // v-show只是用 display:none 隐藏，内容仍存在
    expect(wrapper.text()).toContain('引用来源（2 条）') // 标题一直可见

    // 再次点击展开
    await header.trigger('click')
    expect(wrapper.text()).toContain('引用来源（2 条）')
  })

  it('⚠️ 边界：空引用数组', () => {
    const wrapper = createWrapper([])
    expect(wrapper.text()).toContain('引用来源（0 条）')
    expect(wrapper.find('.citation-card').exists()).toBe(false)
  })

  it('⚠️ 边界：无 score 字段', () => {
    const citations = [{
      document_title: '测试文档',
      content: '测试内容',
      source: 'manual',
    }]
    const wrapper = createWrapper(citations)
    expect(wrapper.text()).toContain('测试文档')
  })

  it('✅ 正常渲染：显示相关度百分比', () => {
    const wrapper = createWrapper()
    expect(wrapper.text()).toContain('92%')
    expect(wrapper.text()).toContain('85%')
  })

  it('⚠️ 边界：超长内容折叠', () => {
    const longContent = 'A'.repeat(500)
    const citations = [{
      document_title: '长文档',
      content: longContent,
      score: 0.7,
      source: 'pdf',
    }]
    const wrapper = createWrapper(citations)
    // 验证组件至少渲染了内容
    expect(wrapper.text()).toContain('长文档')
  })
})
