import { computed, onBeforeUnmount, ref, watch, type Ref } from 'vue'
import { useDocumentVisibility, useEventListener, useIntersectionObserver, usePreferredReducedMotion } from '@vueuse/core'

export function useSliderAutoplay(target: Ref<HTMLElement | null>, count: Ref<number>, advance: () => void, delay = 5000) {
  const visible = ref(false)
  const hovered = ref(false)
  const paused = ref(false)
  const visibility = useDocumentVisibility()
  const reducedMotion = usePreferredReducedMotion()
  const running = computed(() => visible.value && !hovered.value && !paused.value && visibility.value === 'visible' && count.value > 1 && reducedMotion.value !== 'reduce')
  let timer: ReturnType<typeof setInterval> | undefined
  const clear = () => { clearInterval(timer); timer = undefined }

  useIntersectionObserver(target, ([entry]) => {
    visible.value = !!entry?.isIntersecting && entry.intersectionRatio >= .5
  }, { threshold: [0, .5] })
  useEventListener(target, 'mouseenter', () => { hovered.value = true })
  useEventListener(target, 'mouseleave', () => { hovered.value = false })
  function pauseOnInteraction(event: Event) {
    if (event.target instanceof Element && event.target.closest('[data-autoplay-toggle]')) return
    paused.value = true
  }
  useEventListener(target, 'focusin', pauseOnInteraction)
  useEventListener(target, 'pointerdown', pauseOnInteraction)
  watch([running, count], ([enabled]) => {
    clear()
    if (enabled) timer = setInterval(advance, delay)
  }, { immediate: true })
  onBeforeUnmount(clear)

  return { paused, running, autoplayAvailable: computed(() => reducedMotion.value !== 'reduce'), toggle: () => { paused.value = !paused.value } }
}
