<script setup>
import { ref, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Search } from '@element-plus/icons-vue'
import { getCategoryList, getProductList } from '../../api/modules/product'
import InlineCartButton from '../../components/InlineCartButton.vue'

const route = useRoute()
const router = useRouter()

const categories = ref([])
const products = ref([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)
const loading = ref(false)

const searchKeyword = ref(route.query.search || '')
const selectedCategory = ref(route.query.category ? Number(route.query.category) : null)
const sortBy = ref(route.query.ordering || '-created_at')

async function loadCategories() {
  categories.value = await getCategoryList()
}

async function loadProducts() {
  loading.value = true
  try {
    const params = {
      page: currentPage.value,
      page_size: pageSize.value,
      ordering: sortBy.value,
    }
    if (searchKeyword.value) params.search = searchKeyword.value
    if (selectedCategory.value) params.category = selectedCategory.value
    const data = await getProductList(params)
    products.value = data.results || []
    total.value = data.count || 0
  } finally {
    loading.value = false
  }
}

// 搜索防抖 300ms
let searchTimer = null
function handleSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    currentPage.value = 1
    loadProducts()
  }, 300)
}

function handleCategoryChange(catId) {
  selectedCategory.value = catId
  currentPage.value = 1
  loadProducts()
}

function handleSortChange(val) {
  sortBy.value = val
  currentPage.value = 1
  loadProducts()
}

function handlePageChange(page) {
  currentPage.value = page
  loadProducts()
}

onMounted(async () => {
  await loadCategories()
  await loadProducts()
})

watch(() => route.query, (q) => {
  if (q.search !== undefined) searchKeyword.value = q.search || ''
  if (q.category !== undefined) selectedCategory.value = q.category ? Number(q.category) : null
  currentPage.value = 1
  loadProducts()
}, { immediate: false })
</script>

<template>
  <div class="product-list-page">
    <!-- 搜索栏 -->
    <div class="search-bar">
      <el-input
        v-model="searchKeyword"
        placeholder="搜索生鲜商品"
        clearable
        size="large"
        @input="handleSearch"
        @clear="handleSearch"
      >
        <template #prefix>
          <el-icon><Search /></el-icon>
        </template>
      </el-input>
    </div>

    <!-- 分类导航 -->
    <div class="filter-bar">
      <el-button
        :type="selectedCategory === null ? 'primary' : 'default'"
        round
        @click="handleCategoryChange(null)"
      >
        全部
      </el-button>
      <el-button
        v-for="cat in categories"
        :key="cat.id"
        :type="selectedCategory === cat.id ? 'primary' : 'default'"
        round
        @click="handleCategoryChange(cat.id)"
      >
        {{ cat.name }}
      </el-button>

      <div class="sort-group">
        <span>排序：</span>
        <el-select v-model="sortBy" style="width: 130px" @change="handleSortChange">
          <el-option label="最新上架" value="-created_at" />
          <el-option label="价格升序" value="price" />
          <el-option label="价格降序" value="-price" />
          <el-option label="销量优先" value="-sales" />
        </el-select>
      </div>
    </div>

    <!-- 商品网格 -->
    <div class="product-grid" v-loading="loading">
      <div v-for="product in products" :key="product.id" class="product-card">
        <div class="product-image" @click="router.push(`/products/${product.id}`)">
          <img v-if="product.main_image" :src="product.main_image" :alt="product.name" />
          <div v-else class="image-placeholder">{{ product.name.charAt(0) }}</div>
        </div>
        <div class="product-info">
          <h4 @click="router.push(`/products/${product.id}`)">{{ product.name }}</h4>
          <div class="product-meta">
            <span class="price">¥{{ product.price }}</span>
            <span class="sales">销量 {{ product.sales }}</span>
          </div>
          <InlineCartButton :product="product" />
        </div>
      </div>
    </div>

    <!-- 空状态 -->
    <el-empty v-if="!loading && products.length === 0" description="暂无商品" />

    <!-- 分页 -->
    <div class="pagination" v-if="total > pageSize">
      <el-pagination
        v-model:current-page="currentPage"
        :page-size="pageSize"
        :total="total"
        layout="prev, pager, next"
        @current-change="handlePageChange"
        background
      />
    </div>
  </div>
</template>

<style scoped>
.search-bar {
  margin-bottom: 18px;
}
.search-bar :deep(.el-input__wrapper) {
  border-radius: 24px;
  box-shadow: var(--shadow);
  padding: 4px 16px;
}
.filter-bar {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  align-items: center;
  margin-bottom: 20px;
  padding: 14px 16px;
  background: var(--card);
  border-radius: var(--radius);
  box-shadow: var(--shadow);
}
.filter-bar .el-button {
  border-radius: 20px;
}
.sort-group {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 6px;
}
.sort-group span {
  color: var(--text-secondary);
  font-size: 14px;
}
.product-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
  gap: 18px;
  min-height: 200px;
}
.product-card {
  background: var(--card);
  border-radius: var(--radius);
  overflow: hidden;
  transition: all 0.25s;
  box-shadow: var(--shadow);
  border: 1px solid var(--border);
}
.product-card:hover {
  box-shadow: var(--shadow-hover);
  transform: translateY(-4px);
}
.product-image {
  height: 180px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f5f5f5;
  overflow: hidden;
}
.product-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.3s;
}
.product-card:hover .product-image img {
  transform: scale(1.05);
}
.image-placeholder {
  font-size: 48px;
  color: #ccc;
}
.product-info {
  padding: 14px;
}
.product-info h4 {
  margin: 0 0 10px;
  cursor: pointer;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 15px;
  color: var(--text);
}
.product-info h4:hover {
  color: var(--primary);
}
.product-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}
.price {
  color: #f56c6c;
  font-size: 18px;
  font-weight: bold;
}
.sales {
  color: #999;
  font-size: 12px;
}
.pagination {
  display: flex;
  justify-content: center;
  margin-top: 28px;
}

@media (max-width: 768px) {
  .filter-bar {
    flex-direction: column;
    align-items: stretch;
    gap: 8px;
  }
  .sort-group {
    margin-left: 0;
    justify-content: flex-end;
  }
  .product-grid {
    grid-template-columns: repeat(2, 1fr);
    gap: 10px;
  }
}
</style>
