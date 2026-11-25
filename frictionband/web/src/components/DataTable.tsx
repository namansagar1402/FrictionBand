import type { ReactNode } from "react";

export interface Column<Row> {
  readonly header: string;
  /** Numbers are right-aligned and set in the monospaced face with tabular figures. */
  readonly numeric?: boolean;
  readonly cell: (row: Row) => ReactNode;
}

type Props<Row> = {
  caption: string;
  columns: readonly Column<Row>[];
  rows: readonly Row[];
  rowKey: (row: Row, index: number) => string;
  /** Rows to emphasise (for example, line items that changed). */
  isMarked?: (row: Row) => boolean;
  footer?: ReactNode;
  /** Long tables scroll inside a fixed-height frame instead of stretching the page. */
  scroll?: boolean;
};

export function DataTable<Row>({ caption, columns, rows, rowKey, isMarked, footer, scroll = false }: Props<Row>) {
  return (
    <div className={scroll ? "table-frame table-frame-scroll" : "table-frame"} tabIndex={scroll ? 0 : undefined}>
      <table className="data-table">
        <caption>{caption}</caption>
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column.header} scope="col" className={column.numeric ? "num" : undefined}>
                {column.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={rowKey(row, index)} className={isMarked?.(row) ? "is-marked" : undefined}>
              {columns.map((column, columnIndex) =>
                columnIndex === 0 && !column.numeric ? (
                  <th key={column.header} scope="row">{column.cell(row)}</th>
                ) : (
                  <td key={column.header} className={column.numeric ? "num" : undefined}>{column.cell(row)}</td>
                ),
              )}
            </tr>
          ))}
        </tbody>
        {footer && <tfoot>{footer}</tfoot>}
      </table>
    </div>
  );
}
