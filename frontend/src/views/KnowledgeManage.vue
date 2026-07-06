<template>
  <div class="knowledge-page">
    <div class="page-header">
      <h2>📂 知识库管理</h2>
      <div class="header-actions">
        <el-button type="primary" @click="showUpload = true">
          <el-icon><Upload /></el-icon> 上传文件
        </el-button>
        <el-button type="success" @click="showManual = true">
          <el-icon><Edit /></el-icon> 手动录入
        </el-button>
      </div>
    </div>

    <!-- 统计卡片 -->
    <el-row :gutter="16" style="margin-bottom:20px">
      <el-col :span="6">
        <el-statistic title="文档总数" :value="stats.total_documents" />
      </el-col>
      <el-col :span="6">
        <el-statistic title="已完成" :value="stats.completed" />
      </el-col>
      <el-col :span="6">
        <el-statistic title="处理中" :value="stats.processing" />
      </el-col>
      <el-col :span="6">
        <el-statistic title="总分块数" :value="stats.total_chunks" />
      </el-col>
    </el-row>

    <!-- 文档列表 -->
    <el-table :data="documents" v-loading="loading" stripe style="width:100%">
      <el-table-column prop="id" label="ID" width="60" />
      <el-table-column prop="title" label="文档标题" min-width="200" show-overflow-tooltip />
      <el-table-column prop="doc_type" label="类型" width="80">
        <template #default="{ row }">
          <el-tag :type="row.doc_type === 'file' ? 'primary' : 'success'" size="small">
            {{ row.doc_type === 'file' ? '文件' : '手动' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="file_type" label="格式" width="80" />
      <el-table-column prop="chunk_count" label="分块数" width="80" />
      <el-table-column prop="char_count" label="字符数" width="100" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag
            :type="row.status === 'completed' ? 'success' : row.status === 'processing' ? 'warning' : 'danger'"
            size="small"
          >
            {{ row.status === 'completed' ? '已完成' : row.status === 'processing' ? '处理中' : '失败' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="创建时间" width="170">
        <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="150" fixed="right">
        <template #default="{ row }">
          <el-button text type="primary" size="small" @click="viewDocument(row)">查看</el-button>
          <el-popconfirm title="确定删除此文档及向量数据?" @confirm="handleDelete(row.id)">
            <template #reference>
              <el-button text type="danger" size="small">删除</el-button>
            </template>
          </el-popconfirm>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <div style="margin-top:16px;text-align:right">
      <el-pagination
        v-model:current-page="page"
        :page-size="pageSize"
        :total="total"
        layout="total, prev, pager, next"
        @current-change="fetchDocuments"
      />
    </div>

    <!-- 上传对话框 -->
    <el-dialog v-model="showUpload" title="上传文档文件" width="500px" @closed="uploadFile = null">
      <el-upload
        ref="uploadRef"
        drag
        :auto-upload="false"
        :limit="1"
        :on-change="handleFileChange"
        :on-remove="() => uploadFile = null"
        accept=".pdf,.docx,.doc,.xlsx,.xls,.txt,.md,.csv"
      >
        <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
        <div class="el-upload__text">拖拽文件到此处或 <em>点击上传</em></div>
        <template #tip>
          <div class="el-upload__tip">
            支持 PDF、Word、Excel、TXT、Markdown、CSV，最大 {{ maxUploadSize }}MB
          </div>
        </template>
      </el-upload>
      <template #footer>
        <el-button @click="showUpload = false">取消</el-button>
        <el-button type="primary" :loading="uploading" :disabled="!uploadFile" @click="handleUpload">
          开始上传
        </el-button>
      </template>
    </el-dialog>

    <!-- 手动录入对话框 -->
    <el-dialog v-model="showManual" title="手动录入知识" width="600px">
      <el-form :model="manualForm" label-width="80px">
        <el-form-item label="文档标题" required>
          <el-input v-model="manualForm.title" placeholder="请输入文档标题" maxlength="500" show-word-limit />
        </el-form-item>
        <el-form-item label="文档内容" required>
          <el-input
            v-model="manualForm.content"
            type="textarea"
            :rows="10"
            placeholder="请输入知识库内容...&#10;&#10;例如：&#10;- 商品名称、规格参数&#10;- 价格和促销信息&#10;- 使用说明和售后政策"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showManual = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleManualSubmit">提交</el-button>
      </template>
    </el-dialog>

    <!-- 文档详情对话框 -->
    <el-dialog v-model="showDetail" title="文档详情" width="700px">
      <template v-if="detailDoc">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="标题">{{ detailDoc.title }}</el-descriptions-item>
          <el-descriptions-item label="类型">{{ detailDoc.doc_type === 'file' ? '文件上传' : '手动录入' }}</el-descriptions-item>
          <el-descriptions-item label="文件名">{{ detailDoc.filename || '-' }}</el-descriptions-item>
          <el-descriptions-item label="分块数">{{ detailDoc.chunk_count }}</el-descriptions-item>
          <el-descriptions-item label="字符数">{{ detailDoc.char_count }}</el-descriptions-item>
          <el-descriptions-item label="状态">{{ detailDoc.status }}</el-descriptions-item>
        </el-descriptions>
        <div style="margin-top:16px">
          <h4>文档分块内容：</h4>
          <div v-for="chunk in detailChunks" :key="chunk.id" class="chunk-item">
            <el-tag size="small" type="info">块 {{ chunk.chunk_index + 1 }}</el-tag>
            <p>{{ chunk.content }}</p>
          </div>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { knowledgeAPI } from '../api/knowledge'
import { Upload, Edit, UploadFilled } from '@element-plus/icons-vue'

const loading = ref(false)
const documents = ref([])
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const maxUploadSize = 50

const stats = reactive({
  total_documents: 0,
  completed: 0,
  processing: 0,
  failed: 0,
  total_chunks: 0,
})

// 上传
const showUpload = ref(false)
const uploadFile = ref(null)
const uploading = ref(false)

// 手动录入
const showManual = ref(false)
const submitting = ref(false)
const manualForm = reactive({ title: '', content: '' })

// 文档详情
const showDetail = ref(false)
const detailDoc = ref(null)
const detailChunks = ref([])

onMounted(() => {
  fetchDocuments()
  fetchStats()
})

async function fetchDocuments() {
  loading.value = true
  try {
    const res = await knowledgeAPI.getDocuments(page.value, pageSize.value)
    documents.value = res.items
    total.value = res.total
  } finally {
    loading.value = false
  }
}

async function fetchStats() {
  try {
    const res = await knowledgeAPI.getStats()
    Object.assign(stats, res)
  } catch { /* ignore */ }
}

function handleFileChange(file) {
  uploadFile.value = file.raw
}

async function handleUpload() {
  if (!uploadFile.value) return
  uploading.value = true
  try {
    await knowledgeAPI.uploadFile(uploadFile.value)
    ElMessage.success('文件上传成功，正在处理中')
    showUpload.value = false
    uploadFile.value = null
    await fetchDocuments()
    await fetchStats()
  } finally {
    uploading.value = false
  }
}

async function handleManualSubmit() {
  if (!manualForm.title.trim()) {
    ElMessage.warning('请输入文档标题')
    return
  }
  if (!manualForm.content.trim()) {
    ElMessage.warning('请输入文档内容')
    return
  }
  submitting.value = true
  try {
    await knowledgeAPI.createManual(manualForm.title, manualForm.content)
    ElMessage.success('知识录入成功')
    showManual.value = false
    manualForm.title = ''
    manualForm.content = ''
    await fetchDocuments()
    await fetchStats()
  } finally {
    submitting.value = false
  }
}

async function viewDocument(doc) {
  try {
    const res = await knowledgeAPI.getDocument(doc.id)
    detailDoc.value = res.document
    detailChunks.value = res.chunks
    showDetail.value = true
  } catch { /* ignore */ }
}

async function handleDelete(docId) {
  try {
    await knowledgeAPI.deleteDocument(docId)
    ElMessage.success('文档已删除')
    await fetchDocuments()
    await fetchStats()
  } catch { /* ignore */ }
}

function formatTime(iso) {
  if (!iso) return '-'
  return new Date(iso).toLocaleString('zh-CN')
}
</script>

<style scoped>
.knowledge-page {
  padding: 24px;
  height: 100vh;
  overflow-y: auto;
}
.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
}
.page-header h2 {
  font-size: 20px;
  color: #303133;
}
.header-actions {
  display: flex;
  gap: 8px;
}
.chunk-item {
  margin-top: 12px;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
}
.chunk-item p {
  margin-top: 6px;
  line-height: 1.8;
  color: #606266;
}
</style>
