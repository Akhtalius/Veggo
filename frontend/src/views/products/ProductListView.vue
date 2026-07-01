<script setup>
import { ref, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Search } from '@element-plus/icons-vue'
import { getCategoryList, getProductList } from '../../api/modules/product'
import { useCartStore } from '../../stores/cart'
import { ElMessage } from 'element-plus'
import AddToCartDialog from '../../components/AddToCartDialog.vue'

const route = useRoute()
const router = useRouter()
const cartStore = useCartStore()

// 加购弹窗状态
const cartDialogVisible = ref(false)
const selectedProduct = ref(null)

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

async function handleAddCart(product) {
  selectedProduct.value = product
  cartDialogVisible.value = true
}

onMounted(async () => {
  await loadCategories()
  await loadProducts()
})

// 路由参数变化时重新加载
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
        placeholder="搜索商品名称"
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
      <el-button :type="selectedCategory === null ? 'primary' : 'default'" @click="handleCategoryChange(null)">
        全部
      </el-button>
      <el-button
        v-for="cat in categories"
        :key="cat.id"
        :type="selectedCategory === cat.id ? 'primary' : 'default'"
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
          <el-button type="primary" size="small" round @click="handleAddCart(product)">加入购物车</el-button>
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
      />
    </div>
    <!-- 加购弹窗 -->
    <AddToCartDialog v-model:visible="cartDialogVisible" :product="selectedProduct" />
  </div>
</template>

<style scoped>
.search-bar {
  margin-bottom: 16px;
}
.filter-bar {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  align-items: center;
  margin-bottom: 20px;
  padding: 12px;
  background: #fff;
  border-radius: 8px;
}
.sort-group {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 4px;
}
.sort-group span {
  color: #666;
  font-size: 14px;
}
.product-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 16px;
  min-height: 200px;
}
.product-card {
  background: #fff;
  border-radius: 8px;
  overflow: hidden;
  transition: box-shadow 0.2s;
}
.product-card:hover {
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.12);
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
}
.image-placeholder {
  font-size: 48px;
  color: #ccc;
}
.product-info {
  padding: 12px;
}
.product-info h4 {
  margin: 0 0 8px;
  cursor: pointer;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.product-info h4:hover {
  color: var(--primary);
}
.product-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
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
  margin-top: 24px;
}
</style>
