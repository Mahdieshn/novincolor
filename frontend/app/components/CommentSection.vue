<script setup lang="ts">
import { MessageSquare, Reply, UserRound } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import type { Paginated, ProductComment } from '~/types/api'

// Comments of one item (product or blog post). `endpoint` is e.g. /api/products/<slug>/comments/.
const props = defineProps<{ endpoint: string; title?: string }>()

const PREVIEW_COUNT = 3 // comments shown before «نمایش نظرهای بیشتر»

const { data, error, refresh } = await useFetch<Paginated<ProductComment>>(() => props.endpoint, {
  key: `comments:${props.endpoint}`,
  query: { page_size: 100 },
})

const extra = ref<ProductComment[]>([])
const next = ref<string | null>(null)
const loadingMore = ref(false)
const visibleCount = ref(PREVIEW_COUNT)
const replyingTo = ref<number | null>(null)

watch(data, (page) => {
  extra.value = []
  next.value = page?.next ?? null
}, { immediate: true })

const comments = computed(() => [...(data.value?.results ?? []), ...extra.value])
const visibleComments = computed(() => comments.value.slice(0, visibleCount.value))
const hasMore = computed(() => comments.value.length > visibleCount.value || !!next.value)

// First reveals the comments already loaded; once all are shown, fetches the next page.
async function showMore() {
  if (comments.value.length > visibleCount.value) {
    visibleCount.value = comments.value.length
    return
  }
  if (!next.value || loadingMore.value) return
  loadingMore.value = true
  try {
    const page = await $fetch<Paginated<ProductComment>>(next.value)
    extra.value.push(...page.results)
    next.value = page.next
    visibleCount.value = comments.value.length
  } catch {
    useToast().error('دریافت نظرهای بیشتر انجام نشد.')
  } finally {
    loadingMore.value = false
  }
}
</script>

<template>
  <section class="min-w-0 rounded-[1.6rem] border bg-card" aria-labelledby="comments-title">
    <div class="flex items-center gap-3 px-4 py-3 sm:px-6">
      <MessageSquare aria-hidden="true" class="box-content size-[1.15rem] rounded-[.7rem] bg-muted p-[.55rem] text-primary" />
      <h2 id="comments-title" class="font-display text-[clamp(1.05rem,2vw,1.3rem)] font-bold">
        {{ title ?? 'نظرات' }}
        <span v-if="data?.count" class="text-sm font-normal text-muted-foreground">({{ formatNumber(data.count) }})</span>
      </h2>
    </div>

    <div class="grid gap-6 border-t p-4 sm:px-6">
      <CommentForm :endpoint="endpoint" />

      <div v-if="error" class="text-center" role="alert">
        <p class="text-sm text-destructive">دریافت نظرها انجام نشد.</p>
        <Button class="mt-3 cursor-pointer" variant="outline" size="sm" @click="refresh()">تلاش دوباره</Button>
      </div>

      <p v-else-if="!comments.length" class="py-2 text-center text-sm text-muted-foreground">
        هنوز نظری ثبت نشده است. اولین نظر را شما بنویسید.
      </p>

      <ul v-else class="grid gap-5">
        <li v-for="comment in visibleComments" :key="comment.id" class="grid gap-3">
          <article class="rounded-xl bg-muted/40 p-4">
            <header class="flex items-center justify-between gap-3 text-sm">
              <span class="flex min-w-0 items-center gap-2">
                <span class="flex size-8 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary" aria-hidden="true">
                  <UserRound class="size-4" />
                </span>
                <span class="min-w-0 truncate font-semibold">{{ comment.author }}</span>
              </span>
              <time class="text-xs text-muted-foreground" :datetime="comment.created_at">{{ formatDate(comment.created_at) }}</time>
            </header>
            <p class="mt-2 text-sm leading-7 whitespace-pre-line wrap-anywhere">{{ comment.body }}</p>
            <Button
              type="button"
              variant="ghost"
              size="xs"
              class="mt-2 -ms-2 cursor-pointer text-muted-foreground"
              :aria-expanded="replyingTo === comment.id"
              @click="replyingTo = replyingTo === comment.id ? null : comment.id"
            >
              <Reply aria-hidden="true" />
              پاسخ
            </Button>
          </article>

          <ul v-if="comment.replies.length" class="grid gap-3 ps-4 sm:ps-8">
            <li v-for="reply in comment.replies" :key="reply.id">
              <article class="rounded-xl border p-4">
                <header class="flex items-center justify-between gap-3 text-sm">
                  <span class="flex min-w-0 items-center gap-2">
                    <span class="flex size-8 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary" aria-hidden="true">
                      <UserRound class="size-4" />
                    </span>
                    <span class="min-w-0 truncate font-semibold">{{ reply.author }}</span>
                  </span>
                  <time class="text-xs text-muted-foreground" :datetime="reply.created_at">{{ formatDate(reply.created_at) }}</time>
                </header>
                <p class="mt-2 text-sm leading-7 whitespace-pre-line wrap-anywhere">{{ reply.body }}</p>
              </article>
            </li>
          </ul>

          <div v-if="replyingTo === comment.id" class="ps-4 sm:ps-8">
            <CommentForm
              :endpoint="endpoint"
              :parent="comment.id"
              placeholder="پاسخ خود را بنویسید…"
              autofocus
              @sent="replyingTo = null"
              @cancel="replyingTo = null"
            />
          </div>
        </li>
      </ul>

      <Button v-if="hasMore" variant="outline" class="mx-auto cursor-pointer" :disabled="loadingMore" @click="showMore">
        {{ loadingMore ? 'در حال دریافت…' : 'نمایش نظرهای بیشتر' }}
      </Button>
    </div>
  </section>
</template>
