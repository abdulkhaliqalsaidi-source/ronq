<template>
  <div class="product-reviews-section mt-8 pt-6 border-t">
    <!-- Tabs: Reviews vs Questions -->
    <div class="d-flex align-center gap-4 border-b mb-6">
      <button
        class="tab-btn pb-3 text-subtitle-1 font-weight-black"
        :class="{ active: activeTab === 'reviews' }"
        @click="activeTab = 'reviews'"
      >
        <v-icon size="20" class="me-1">mdi-star-outline</v-icon>
        تقييمات العملاء ({{ reviewsCount }})
      </button>
      <button
        class="tab-btn pb-3 text-subtitle-1 font-weight-black"
        :class="{ active: activeTab === 'questions' }"
        @click="activeTab = 'questions'"
      >
        <v-icon size="20" class="me-1">mdi-help-circle-outline</v-icon>
        الأسئلة والأجوبة ({{ questions.length }})
      </button>
    </div>

    <!-- Tab 1: Reviews -->
    <div v-if="activeTab === 'reviews'" class="reviews-tab">
      <!-- Ratings Summary & Breakdown Grid -->
      <div class="rating-breakdown-card jarir-card bg-white pa-6 mb-6">
        <div class="d-flex flex-column flex-md-row gap-6 align-md-center justify-space-between">
          <!-- Overall Rating -->
          <div class="overall-rating text-center pe-md-6 border-md-l">
            <div class="text-h3 font-weight-black text-navy">{{ Number(overallRating || 0).toFixed(1) }}</div>
            <div class="d-flex justify-center my-1 gap-1">
              <v-icon
                v-for="star in 5"
                :key="star"
                size="18"
                :color="star <= Math.round(overallRating || 0) ? '#D4AF37' : '#EEEEEE'"
              >
                mdi-star
              </v-icon>
            </div>
            <div class="text-caption text-grey">استناداً إلى {{ reviewsCount }} تقييم</div>
            <v-btn
              color="#181818"
              size="small"
              class="font-weight-bold mt-3 text-white"
              prepend-icon="mdi-pencil"
              @click="showReviewDialog = true"
            >
              اكتب تقييماً
            </v-btn>
          </div>

          <!-- Breakdown Bars -->
          <div class="breakdown-bars flex-grow-1">
            <div
              v-for="star in [5, 4, 3, 2, 1]"
              :key="star"
              class="d-flex align-center ga-3 mb-2"
            >
              <span class="text-caption font-weight-bold text-navy star-label">{{ star }} نجوم</span>
              <div class="progress-track flex-grow-1 bg-grey-lighten-3 rounded-xs overflow-hidden">
                <div
                  class="progress-fill"
                  :style="{ width: `${getStarPercentage(star)}%` }"
                ></div>
              </div>
              <span class="text-caption text-grey star-count">{{ getStarCount(star) }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Reviews List -->
      <div v-if="reviewsLoading" class="text-center py-6">
        <v-progress-circular indeterminate color="#9E1F63" />
      </div>

      <div v-else-if="reviews.length === 0" class="empty-reviews text-center py-6 text-grey">
        <v-icon size="40" color="#d1d5db" class="mb-2">mdi-message-draw</v-icon>
        <p class="text-body-2 mb-2">كن أول من يقيّم هذا المنتج ويشارك تجربته مع زوار رَوْنَق.</p>
        <v-btn color="#9E1F63" variant="outlined" size="small" @click="showReviewDialog = true">
          أضف أول تقييم
        </v-btn>
      </div>

      <div v-else class="reviews-list d-flex flex-column gap-3">
        <article
          v-for="rev in reviews"
          :key="rev.id"
          class="review-item jarir-card bg-white pa-4"
        >
          <div class="d-flex justify-space-between align-center mb-2">
            <div class="d-flex align-center gap-2">
              <span class="font-weight-bold text-navy text-body-2">{{ rev.reviewer_name }}</span>
              <span v-if="rev.is_verified_purchase" class="verified-badge text-caption">
                <v-icon size="14" color="#059669">mdi-check-decagram</v-icon>
                تجربة موثقة
              </span>
            </div>
            <span class="text-caption text-grey">{{ formatDate(rev.created_at) }}</span>
          </div>

          <div class="d-flex align-center gap-1 mb-2">
            <v-icon
              v-for="star in 5"
              :key="star"
              size="15"
              :color="star <= rev.rating ? '#D4AF37' : '#EEEEEE'"
            >
              mdi-star
            </v-icon>
          </div>

          <h4 v-if="rev.title" class="text-subtitle-2 font-weight-bold text-navy mb-1">{{ rev.title }}</h4>
          <p class="text-body-2 text-grey-darken-2 mb-3">{{ rev.comment }}</p>

          <div class="d-flex justify-space-between align-center border-t pt-2 mt-2">
            <span class="text-caption text-grey">هل كان هذا التقييم مفيداً؟</span>
            <button
              type="button"
              class="helpful-btn text-caption text-grey-darken-2 d-flex align-center gap-1"
              :class="{ voted: votedReviews.has(rev.id) }"
              @click="handleVoteHelpful(rev)"
            >
              <v-icon size="16">mdi-thumb-up-outline</v-icon>
              مفيد ({{ rev.helpful_votes || 0 }})
            </button>
          </div>
        </article>
      </div>
    </div>

    <!-- Tab 2: Questions & Answers -->
    <div v-else class="questions-tab">
      <div class="d-flex justify-space-between align-center mb-4">
        <div>
          <h3 class="text-subtitle-1 font-weight-bold text-navy mb-1">أسئلة الزوار وإجابات فريق رَوْنَق</h3>
          <p class="text-caption text-grey mb-0">اطرح أي سؤال حول المكونات، نوع البشرة المناسب، أو الأصالة.</p>
        </div>
        <v-btn
          color="#181818"
          size="small"
          class="text-white"
          prepend-icon="mdi-help-circle"
          @click="showQuestionDialog = true"
        >
          اطرح سؤالاً
        </v-btn>
      </div>

      <div v-if="questions.length === 0" class="empty-questions text-center py-6 text-grey jarir-card bg-white pa-6">
        <v-icon size="40" color="#d1d5db" class="mb-2">mdi-comment-question-outline</v-icon>
        <p class="text-body-2 mb-2">لا توجد أسئلة مسجلة حول هذا المنتج حتى الآن.</p>
        <v-btn color="#9E1F63" variant="outlined" size="small" @click="showQuestionDialog = true">
          كن أول من يطرح سؤالاً
        </v-btn>
      </div>

      <div v-else class="questions-list d-flex flex-column gap-3">
        <div
          v-for="q in questions"
          :key="q.id"
          class="question-item jarir-card bg-white pa-4"
        >
          <div class="d-flex align-start gap-2 mb-2">
            <span class="q-badge font-weight-black">س</span>
            <div class="flex-1">
              <div class="font-weight-bold text-navy text-body-2">{{ q.question }}</div>
              <div class="text-caption text-grey">{{ q.customer_name || 'زائر رَوْنَق' }} — {{ formatDate(q.created_at) }}</div>
            </div>
          </div>

          <div v-if="q.answer" class="answer-box bg-grey-lighten-4 pa-3 mt-2 rounded-xs d-flex align-start gap-2">
            <span class="a-badge font-weight-black text-jarir-red">ج</span>
            <div>
              <div class="text-body-2 text-grey-darken-3">{{ q.answer }}</div>
              <div class="text-caption text-jarir-red font-weight-bold mt-1">فريق منصة رَوْنَق للجمال</div>
            </div>
          </div>
          <div v-else class="text-caption text-grey mt-2">
            <v-icon size="14">mdi-clock-outline</v-icon> قيد المراجعة والرد من فريق الدليل
          </div>
        </div>
      </div>
    </div>

    <!-- Review Submission Dialog -->
    <v-dialog v-model="showReviewDialog" max-width="520">
      <div class="jarir-card bg-white pa-6">
        <div class="d-flex justify-space-between align-center mb-4">
          <h3 class="text-h6 font-weight-black text-navy mb-0">كتابة تقييم للمنتج</h3>
          <v-btn icon="mdi-close" variant="text" size="small" @click="showReviewDialog = false" />
        </div>

        <form @submit.prevent="submitReviewForm">
          <!-- Rating Stars Picker -->
          <div class="mb-4 text-center">
            <div class="text-caption text-grey-darken-1 mb-2">اختر التقييم العام</div>
            <div class="d-flex justify-center gap-2">
              <button
                v-for="star in 5"
                :key="star"
                type="button"
                class="star-pick-btn"
                @click="reviewRating = star"
              >
                <v-icon size="28" :color="star <= reviewRating ? '#D4AF37' : '#EEEEEE'">
                  mdi-star
                </v-icon>
              </button>
            </div>
          </div>

          <v-text-field
            v-model="reviewerName"
            label="اسمك الكامل *"
            density="compact"
            variant="outlined"
            required
            class="mb-3"
          />

          <v-text-field
            v-model="reviewTitle"
            label="عنوان مختصر للتقييم (اختياري)"
            density="compact"
            variant="outlined"
            class="mb-3"
          />

          <v-textarea
            v-model="reviewComment"
            label="اكتب تفاصيل تجربتك مع المنتج *"
            density="compact"
            variant="outlined"
            rows="3"
            required
            class="mb-4"
          />

          <v-btn
            type="submit"
            block
            color="#181818"
            size="large"
            class="font-weight-bold text-white"
            :loading="submittingReview"
            :disabled="!reviewerName || !reviewComment"
          >
            إرسال التقييم
          </v-btn>
        </form>
      </div>
    </v-dialog>

    <!-- Question Submission Dialog -->
    <v-dialog v-model="showQuestionDialog" max-width="500">
      <div class="jarir-card bg-white pa-6">
        <div class="d-flex justify-space-between align-center mb-4">
          <h3 class="text-h6 font-weight-black text-navy mb-0">اطرح سؤالاً عن المنتج</h3>
          <v-btn icon="mdi-close" variant="text" size="small" @click="showQuestionDialog = false" />
        </div>

        <form @submit.prevent="submitQuestionForm">
          <v-text-field
            v-model="questionName"
            label="اسمك الكامل *"
            density="compact"
            variant="outlined"
            required
            class="mb-3"
          />

          <v-textarea
            v-model="questionText"
            label="سؤالك *"
            placeholder="مثال: هل يناسب هذا المنتج البشرة الحساسة أو الجافة؟"
            density="compact"
            variant="outlined"
            rows="3"
            required
            class="mb-4"
          />

          <v-btn
            type="submit"
            block
            color="#181818"
            size="large"
            class="font-weight-bold text-white"
            :loading="submittingQuestion"
            :disabled="!questionName || !questionText"
          >
            إرسال السؤال
          </v-btn>
        </form>
      </div>
    </v-dialog>

    <v-snackbar v-model="snackOpen" :color="snackColor" timeout="2500">
      {{ snackMessage }}
    </v-snackbar>
  </div>
</template>

<script setup>
import { ref, shallowRef, computed, onMounted } from 'vue'
import { reviewsApi } from '@/api'

const props = defineProps({
  productSlug: { type: String, required: true },
  initialRating: { type: [Number, String], default: 0 },
  initialReviewsCount: { type: Number, default: 0 },
})

const activeTab = shallowRef('reviews')
const reviews = ref([])
const breakdown = ref({})
const questions = ref([])
const reviewsLoading = shallowRef(false)

const showReviewDialog = shallowRef(false)
const showQuestionDialog = shallowRef(false)
const submittingReview = shallowRef(false)
const submittingQuestion = shallowRef(false)

const reviewRating = shallowRef(5)
const reviewerName = shallowRef(localStorage.getItem('jarir_user_name') || '')
const reviewTitle = shallowRef('')
const reviewComment = shallowRef('')

const questionName = shallowRef(localStorage.getItem('jarir_user_name') || '')
const questionText = shallowRef('')

const votedReviews = ref(new Set())
const snackOpen = shallowRef(false)
const snackColor = shallowRef('success')
const snackMessage = shallowRef('')

const overallRating = computed(() => props.initialRating)
const reviewsCount = computed(() => reviews.value.length || props.initialReviewsCount)

function getStarCount(star) {
  return breakdown.value[star] || 0
}

function getStarPercentage(star) {
  if (!reviewsCount.value) return 0
  const count = getStarCount(star)
  return Math.round((count / reviewsCount.value) * 100)
}

function formatDate(iso) {
  if (!iso) return ''
  try {
    return new Date(iso).toLocaleDateString('ar-SA', { year: 'numeric', month: 'short', day: 'numeric' })
  } catch {
    return iso
  }
}

async function loadReviewsAndQuestions() {
  reviewsLoading.value = true
  try {
    const revRes = await reviewsApi.getProductReviews(props.productSlug)
    reviews.value = revRes.data.results || revRes.data || []
    if (revRes.data.summary) breakdown.value = revRes.data.summary
  } catch {
    reviews.value = []
  } finally {
    reviewsLoading.value = false
  }

  try {
    const qRes = await reviewsApi.getProductQuestions(props.productSlug)
    questions.value = qRes.data.results || qRes.data || []
  } catch {
    questions.value = []
  }
}

async function handleVoteHelpful(rev) {
  if (votedReviews.value.has(rev.id)) return
  try {
    const res = await reviewsApi.voteHelpful(rev.id)
    rev.helpful_votes = res.data.helpful_votes ?? (rev.helpful_votes + 1)
    votedReviews.value.add(rev.id)
    snackColor.value = 'success'
    snackMessage.value = 'شكراً لتقييمك'
    snackOpen.value = true
  } catch (err) {
    snackColor.value = 'warning'
    snackMessage.value = err.userMessage || 'تم التصويت مسبقاً'
    snackOpen.value = true
  }
}

async function submitReviewForm() {
  submittingReview.value = true
  try {
    const res = await reviewsApi.submitReview(props.productSlug, {
      reviewer_name: reviewerName.value,
      rating: reviewRating.value,
      title: reviewTitle.value,
      comment: reviewComment.value,
    })
    reviews.value.unshift(res.data)
    showReviewDialog.value = false
    reviewComment.value = ''
    reviewTitle.value = ''
    snackColor.value = 'success'
    snackMessage.value = 'تم نشر تقييمك بنجاح. شكراً لمشاركتك!'
    snackOpen.value = true
  } catch (err) {
    snackColor.value = 'error'
    snackMessage.value = err.userMessage || 'تعذر إرسال التقييم. حاول مجدداً.'
    snackOpen.value = true
  } finally {
    submittingReview.value = false
  }
}

async function submitQuestionForm() {
  submittingQuestion.value = true
  try {
    const res = await reviewsApi.submitQuestion(props.productSlug, {
      customer_name: questionName.value,
      question: questionText.value,
    })
    questions.value.unshift(res.data)
    showQuestionDialog.value = false
    questionText.value = ''
    snackColor.value = 'success'
    snackMessage.value = 'تم إرسال سؤالك وسيرد فريق الدعم قريباً.'
    snackOpen.value = true
  } catch (err) {
    snackColor.value = 'error'
    snackMessage.value = err.userMessage || 'تعذر إرسال السؤال. حاول مجدداً.'
    snackOpen.value = true
  } finally {
    submittingQuestion.value = false
  }
}

onMounted(() => {
  if (props.productSlug) {
    loadReviewsAndQuestions()
  }
})
</script>

<style scoped>
.text-navy {
  color: var(--midad-text);
}
.text-jarir-red {
  color: var(--midad-primary);
}

.tab-btn {
  background: none;
  border: none;
  border-bottom: 2px solid transparent;
  color: var(--jarir-text-muted);
  cursor: pointer;
  transition: all 0.15s ease;
}

.tab-btn.active {
  color: var(--midad-primary);
  border-bottom-color: var(--midad-primary);
}

.overall-rating {
  min-width: 160px;
}

.star-label {
  min-width: 56px;
}

.star-count {
  min-width: 28px;
  text-align: end;
}

.progress-track {
  height: 8px;
}

.progress-fill {
  height: 100%;
  background: var(--midad-accent);
  border-radius: 2px;
}

.verified-badge {
  background: #f1fdf4;
  color: #2E7D32;
  font-weight: 700;
  padding: 2px 6px;
  border-radius: 4px;
  display: inline-flex;
  align-items: center;
  gap: 3px;
}

.helpful-btn {
  background: none;
  border: 1px solid var(--jarir-border);
  border-radius: 4px;
  padding: 3px 8px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.helpful-btn:hover,
.helpful-btn.voted {
  border-color: #2E7D32;
  color: #2E7D32;
}

.q-badge, .a-badge {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--midad-primary);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.75rem;
}

.a-badge {
  background: var(--midad-primary-light);
  color: var(--midad-primary);
}

.star-pick-btn {
  background: none;
  border: none;
  cursor: pointer;
  padding: 2px;
}
</style>
