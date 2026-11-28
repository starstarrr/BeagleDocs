// SPDX-License-Identifier: MIT
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include "ptcore/bm25.hpp"
#include "ptcore/fusion.hpp"
#include "ptcore/graph.hpp"
#include "ptcore/tokenize.hpp"
#include "ptcore/vector_index.hpp"

namespace py = pybind11;
using namespace ptcore;

PYBIND11_MODULE(_ptcore, m) {
  m.doc() = "PaperTrail C++ compute core: hybrid retrieval, dedup and obligation planning";

  m.def("tokenize", &tokenize, py::arg("text"));
  m.def("rrf", &rrf, py::arg("lists"), py::arg("k_const") = 60.0, py::call_guard<py::gil_scoped_release>());
  m.def("simhash", &simhash, py::arg("text"));
  m.def("hamming", &hamming, py::arg("a"), py::arg("b"));

  py::class_<Bm25Index>(m, "Bm25Index")
      .def(py::init<double, double>(), py::arg("k1") = 1.2, py::arg("b") = 0.75)
      .def("add", &Bm25Index::add, py::arg("id"), py::arg("text"))
      .def("remove", &Bm25Index::remove, py::arg("id"))
      .def("search", &Bm25Index::search, py::arg("query"), py::arg("k"), py::call_guard<py::gil_scoped_release>())
      .def("__len__", &Bm25Index::size);

  py::class_<VectorIndex>(m, "VectorIndex")
      .def(py::init<std::size_t>(), py::arg("dim"))
      .def("add", &VectorIndex::add, py::arg("id"), py::arg("vector"))
      .def("remove", &VectorIndex::remove, py::arg("id"))
      .def("search", &VectorIndex::search, py::arg("vector"), py::arg("k"), py::call_guard<py::gil_scoped_release>())
      .def("mmr", &VectorIndex::mmr, py::arg("ids"), py::arg("relevance"), py::arg("lambda_"), py::arg("k"),
           py::call_guard<py::gil_scoped_release>())
      .def("similarity", &VectorIndex::similarity, py::arg("a"), py::arg("b"))
      .def_property_readonly("dim", &VectorIndex::dim)
      .def("__len__", &VectorIndex::size);

  // analyze(nodes=[(id, duration, due_or_None)], edges=[(pre, dep)], today, window_days, capacity_days) -> dict
  m.def(
      "analyze",
      [](const std::vector<std::tuple<NodeId, std::int64_t, std::optional<std::int64_t>>>& raw,
         const std::vector<std::pair<NodeId, NodeId>>& edges, std::int64_t today, std::int64_t window_days,
         std::int64_t capacity_days) {
        std::vector<Obligation> nodes;
        nodes.reserve(raw.size());
        for (const auto& [id, dur, due] : raw) nodes.push_back({id, dur, due});
        Analysis a;
        {
          py::gil_scoped_release release;
          a = analyze(nodes, edges, today, window_days, capacity_days);
        }
        py::list conflicts;
        for (const auto& c : a.conflicts) {
          py::dict d;
          d["kind"] = c.kind;
          d["nodes"] = c.nodes;
          d["value"] = c.value;
          d["day"] = c.day;
          conflicts.append(d);
        }
        py::dict out;
        out["order"] = a.order;
        out["cycles"] = a.cycles;
        out["latest_start"] = a.latest_start;
        out["slack"] = a.slack;
        out["critical_path"] = a.critical_path;
        out["conflicts"] = conflicts;
        return out;
      },
      py::arg("nodes"), py::arg("edges"), py::arg("today"), py::arg("window_days") = 7, py::arg("capacity_days") = 5);
}
