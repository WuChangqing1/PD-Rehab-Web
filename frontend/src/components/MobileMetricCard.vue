<script setup lang="ts">
import {t} from '@/i18n'
import {formatMetric} from '@/followup/mobileMetrics'
import type {MobileMetric} from '@/followup/mobileMetrics'
defineProps<{metric:MobileMetric;label:string}>()
</script>
<template>
  <div class="mobile-metrics__item">
    <span>{{label}}</span>
    <strong>{{formatMetric(metric)}} <small v-if="!['ratio','count','number'].includes(metric.unit)">{{metric.unit}}</small></strong>
    <small v-if="metric.value==null">{{t(metric.availability==='NOT_APPLICABLE' ? '不适用' : metric.availability==='INSUFFICIENT_SAMPLES' ? '样本不足' : metric.availability==='NO_SAMPLES' ? '无有效样本' : '未记录')}}</small>
    <small v-else-if="metric.denominator!=null">{{metric.numerator}} / {{metric.denominator}}</small>
    <small v-if="metric.sample_count!=null && metric.denominator==null">{{t('样本数')}}：{{metric.sample_count}}</small>
  </div>
</template>
<style scoped>
.mobile-metrics__item{display:flex;flex-direction:column;gap:6px;padding:14px;border:1px solid var(--el-border-color);border-radius:10px;overflow-wrap:anywhere}.mobile-metrics__item strong{font-size:23px}.mobile-metrics__item small{font-weight:normal;font-size:13px}
</style>
