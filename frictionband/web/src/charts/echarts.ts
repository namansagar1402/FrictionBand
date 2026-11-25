/** ECharts, registered with only the pieces this site draws. */
import { BarChart, CustomChart, LineChart, ScatterChart } from "echarts/charts";
import type {
  BarSeriesOption, CustomSeriesOption, LineSeriesOption, ScatterSeriesOption,
} from "echarts/charts";
import { GridComponent, MarkAreaComponent, MarkLineComponent, TooltipComponent } from "echarts/components";
import type {
  GridComponentOption, MarkAreaComponentOption, MarkLineComponentOption, TooltipComponentOption,
} from "echarts/components";
import * as echarts from "echarts/core";
import type { ComposeOption } from "echarts/core";
import { SVGRenderer } from "echarts/renderers";

echarts.use([
  BarChart, CustomChart, LineChart, ScatterChart,
  GridComponent, MarkAreaComponent, MarkLineComponent, TooltipComponent,
  SVGRenderer,
]);

export type ChartOption = ComposeOption<
  | BarSeriesOption | CustomSeriesOption | LineSeriesOption | ScatterSeriesOption
  | GridComponentOption | MarkAreaComponentOption | MarkLineComponentOption | TooltipComponentOption
>;

export type { BarSeriesOption, CustomSeriesOption, LineSeriesOption, ScatterSeriesOption };
export { echarts };
