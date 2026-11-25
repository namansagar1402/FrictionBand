import { useId, type ReactNode } from "react";

export interface Column<Row> {
  readonly header: string;
  /** Numbers are right-aligned and set with tabular figures. */
  readonly numeric?: boolean;
  /** A column of longer text (a charge, a regime, a description): it may wrap and keeps a readable width. */
  readonly wide?: boolean;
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

function cellClass<Row>(column: Column<Row>): string | undefined {
  if (column.numeric) return "num";
  return column.wide ? "col-wide" : undefined;
}

/**
 * A table in a rounded frame. The caption sits above the scrolling area, so it stays readable when a wide
 * table is scrolled sideways on a phone; it names the table through aria-labelledby.
 */
export function DataTable<Row>({ caption, columns, rows, rowKey, isMarked, footer, scroll = false }: Props<Row>) {
  const captionId = useId();
  return (
    <div className="table-frame">
      <p id={captionId} className="table-caption">{caption}</p>
      <div className={scroll ? "table-scroll is-tall" : "table-scroll"} tabIndex={scroll ? 0 : undefined}>
        <table className="data-table" aria-labelledby={captionId}>
          <thead>
            <tr>
              {columns.map((column) => (
                <th key={column.header} scope="col" className={cellClass(column)}>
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
                    <th key={column.header} scope="row" className={cellClass(column)}>{column.cell(row)}</th>
                  ) : (
                    <td key={column.header} className={cellClass(column)}>{column.cell(row)}</td>
                  ),
                )}
              </tr>
            ))}
          </tbody>
          {footer && <tfoot>{footer}</tfoot>}
        </table>
      </div>
    </div>
  );
}
