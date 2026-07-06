<template>
  <div class="citations-container">
    <div class="citations-header" @click="expanded = !expanded">
      <span class="citations-title">📖 引用来源（{{ citations.length }} 条）</span>
      <el-icon :class="{ rotated: expanded }"><ArrowDown /></el-icon>
    </div>
    <div v-show="expanded" class="citations-body">
      <div v-for="(cite, idx) in citations" :key="idx" class="citation-card">
        <div class="citation-header">
          <div class="citation-info">
            <el-tag type="primary" size="small" effect="dark">📄 {{ cite.document_title }}</el-tag>
            <el-tag v-if="cite.source" size="small" type="info" effect="plain">
              {{ sourceLabel(cite.source) }}
            </el-tag>
          </div>
          <div v-if="cite.score" class="citation-score">
            <div class="score-bar">
              <div class="score-fill" :style="{ width: scorePercent(cite.score) + '%' }"></div>
            </div>
            <span class="score-text">{{ scorePercent(cite.score) }}%</span>
          </div>
        </div>
        <div class="citation-content" :class="{ collapsed: !citeExpanded[idx] }">
          {{ cite.content }}
        </div>
        <div v-if="cite.content && cite.content.length > 200" class="citation-toggle">
          <el-button text size="small" type="primary" @click="toggleCite(idx)">
            {{ citeExpanded[idx] ? '收起' : '展开全部' }}
          </el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { ArrowDown } from '@element-plus/icons-vue'

const props = defineProps({
  citations: {
    type: Array,
    default: () => [],
  },
})

const expanded = ref(true)
const citeExpanded = reactive({})

function sourceLabel(source) {
  const map = {
    manual: '手动录入',
    file: '文件上传',
    pdf: 'PDF',
    excel: 'Excel',
  }
  return map[source] || source
}

function scorePercent(score) {
  return Math.round(score * 100)
}

function toggleCite(idx) {
  citeExpanded[idx] = !citeExpanded[idx]
}
</script>

<style scoped>
.citations-container {
  margin-top: 12px;
  border: 1px solid #e0e0e0;
  border-radius: 10px;
  overflow: hidden;
  background: #fafafa;
}
.citations-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 14px;
  cursor: pointer;
  user-select: none;
  background: #f5f7fa;
  transition: background 0.2s;
}
.citations-header:hover {
  background: #ebeef5;
}
.citations-title {
  font-size: 13px;
  font-weight: 600;
  color: #606266;
}
.citations-header .el-icon {
  transition: transform 0.3s;
}
.citations-header .el-icon.rotated {
  transform: rotate(180deg);
}
.citations-body {
  padding: 8px 14px 14px;
}
.citation-card {
  margin-top: 10px;
  padding: 12px;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #ebeef5;
}
.citation-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
  gap: 8px;
}
.citation-info {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}
.citation-score {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}
.score-bar {
  width: 60px;
  height: 6px;
  background: #e8e8e8;
  border-radius: 3px;
  overflow: hidden;
}
.score-fill {
  height: 100%;
  background: linear-gradient(90deg, #67c23a, #409eff);
  border-radius: 3px;
  transition: width 0.5s;
}
.score-text {
  font-size: 12px;
  color: #909399;
  min-width: 32px;
}
.citation-content {
  font-size: 13px;
  line-height: 1.8;
  color: #606266;
  white-space: pre-wrap;
}
.citation-content.collapsed {
  max-height: 100px;
  overflow: hidden;
  position: relative;
}
.citation-content.collapsed::after {
  content: '';
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  height: 40px;
  background: linear-gradient(transparent, #fff);
}
.citation-toggle {
  text-align: right;
  margin-top: 4px;
}
</style>
