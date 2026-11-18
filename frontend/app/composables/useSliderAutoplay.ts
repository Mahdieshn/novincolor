import { computed, onBeforeUnmount, ref, watch, type Ref } from 'vue'
import { useDocumentVisibility, useEventListener, useIntersectionObserver, usePreferredReducedMotion } from '@vueuse/core'

export function useSliderAutoplay(target: Ref<HTMLElement | null>, count: Ref<number>, advance: () => void, delay = 5000) {
  const visible = ref(false)
  const hovered = ref(false)
  const visibility = useDocumentVisibility()
  const reducedMotion = usePreferredReducedMotion()
  const running = computed(() => visible.value && !hovered.value && visibility.value === 'visible' && count.value > 1 && reducedMotion.value !== 'reduce')
  let timer: ReturnType<typeof setInterval> | undefined
  const clear = () => { clearInterval(timer); timer = undefined }

  useIntersectionObserver(target, ([entry]) => {
    visible.value = !!entry?.isIntersecting && entry.intersectionRatio >= .5
  }, { threshold: [0, .5] })
  // Only a real mouse pauses it while hovering; on touch, hover would stick and stop the slider for good.
  useEventListener(target, 'pointerenter', (event: PointerEvent) => { hovered.value = event.pointerType === 'mouse' })
  useEventListener(target, 'pointerleave', () => { hovered.value = false })
  watch([running, count], ([enabled]) => {
    clear()
    if (enabled) timer = setInterval(advance, delay)
  }, { immediate: true })
  onBeforeUnmount(clear)

  return { running }
}
