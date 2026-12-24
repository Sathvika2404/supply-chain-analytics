// param_carrying_cost: what-if table for the annual inventory carrying-cost rate (5% to 40%).
// The rate is an ASSUMPTION chosen by the report user, not a figure from the data.
let
    Source = Table.FromList(List.Transform({5..40}, each _ / 100), Splitter.SplitByNothing(), {"carrying_cost_rate"}),
    Typed = Table.TransformColumnTypes(Source, {{"carrying_cost_rate", type number}})
in
    Typed
