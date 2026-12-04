/*
 * This file is part of Cosmonium.
 *
 * Copyright (C) 2018-2026 Laurent Deru.
 *
 * Cosmonium is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * Cosmonium is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with Cosmonium.  If not, see <http://www.gnu.org/licenses/>.
 */

#ifndef ANCHOR_H
#define ANCHOR_H

#include "referenceCount.h"
#include "pandabase.h"
#include "luse.h"
#include "type_utils.h"
#include "objectName.h"
#include "sceneAnchor.h"
#include "vector_string.h"
#include <string>
#include <algorithm>

class AnchorTraverser;
class CameraAnchor;
class StellarAnchor;
class SystemAnchor;

class AnchorTreeBase : public TypedObject, public ReferenceCount
{
public:
  AnchorTreeBase(unsigned int anchor_class);
  virtual ~AnchorTreeBase(void);

  AnchorTreeBase *get_parent(void) const;
  void set_parent(AnchorTreeBase *parent);
  MAKE_PROPERTY(parent, get_parent, set_parent); //TODO: keep set parent ?

  virtual void set_rebuild_needed(void);

  virtual void rebuild(void) = 0;

  virtual void traverse(AnchorTraverser &visitor) = 0;

PUBLISHED:
  int content;
  bool rebuild_needed;

public:
  PT(AnchorTreeBase) parent;

  MAKE_TYPE_2("AnchorTreeBase", TypedObject, ReferenceCount);
};


class AnchorBase : public AnchorTreeBase
{
PUBLISHED:
  enum AnchorClass {
    Emissive   = 1,
    Reflective = 2,
    System = 4,
    OctreeSystem = 8
  };

  // Static properties of the object the anchor refers to.
  enum ObjectFlags {
    VirtualObject           = 1 << 0,
    Background              = 1 << 1,
    // Set when the object emits light irrespective of its anchor class
    EmitsLight              = 1 << 2
  };

public:
  AnchorBase(
      unsigned int anchor_class,
      PyObject *ref_object,
      LColor point_color,
      const vector_string &names);

PUBLISHED:
  AnchorBase(
      unsigned int anchor_class,
      PyObject *ref_object,
      LColor point_color,
      PyObject *names = nullptr);

  virtual ~AnchorBase(void);

  PyObject *get_object(void) const;
  void set_body(PyObject *ref_object); //TODO: Is set needed ?
  MAKE_PROPERTY(body, get_object, set_body);

  SceneAnchor *get_scene_anchor(void) const;
  void set_scene_anchor(SceneAnchor *scene_anchor);
  MAKE_PROPERTY(scene_anchor, get_scene_anchor, set_scene_anchor);

  LColor get_point_color(void) const;
  void set_point_color(LColor color);
  MAKE_PROPERTY(point_color, get_point_color, set_point_color);

  // Object flags management
  unsigned int get_object_flags(void) const;
  void set_object_flags(unsigned int flags);
  MAKE_PROPERTY(object_flags, get_object_flags, set_object_flags);

  INLINE bool get_flag(unsigned int flag) const;
  INLINE void set_flag(unsigned int flag, bool value);

  INLINE bool get_virtual_object(void) const;
  INLINE void set_virtual_object(bool value);
  MAKE_PROPERTY(virtual_object, get_virtual_object, set_virtual_object);

  INLINE bool get_background(void) const;
  INLINE void set_background(bool value);
  MAKE_PROPERTY(background, get_background, set_background);

  INLINE bool get_emits_light(void) const;
  INLINE void set_emits_light(bool value);
  MAKE_PROPERTY(emits_light, get_emits_light, set_emits_light);

  // Body class, used by the annotations to retrieve the display settings
  std::string get_body_class(void) const;
  void set_body_class(const std::string &body_class);
  MAKE_PROPERTY(body_class, get_body_class, set_body_class);

  // Object id, used for color picking and for the global objects database
  int get_oid(void) const;
  void set_oid(int oid);
  MAKE_PROPERTY(oid, get_oid, set_oid);

  LColor get_oid_color(void) const;
  void set_oid_color(LColor oid_color);
  MAKE_PROPERTY(oid_color, get_oid_color, set_oid_color);

  // True when the object emits its own light, either because of its anchor
  // class or because the EmitsLight flag is set. Overridden by SystemAnchor to
  // delegate to its primary.
  virtual bool is_emissive(void) const;

  // Text to use for the object label. Overridden by SystemAnchor to delegate to
  // its primary.
  virtual std::string get_label_text(void) const;

  // Name management methods
  std::string get_name(void) const;
  ObjectNames *get_names(void);
  void set_names(const vector_string &names);
  unsigned int get_num_source_names(void) const;
  std::string get_source_name_at(unsigned int index) const;
  std::string get_c_name(void) const;
  std::string get_ascii_name(void) const;
  std::string get_description(void) const;
  void set_description(const std::string &description);
  bool _is_named(const std::string &name_up) const;
  virtual std::string get_fullname(const std::string &separator = "/") const;

  MAKE_SEQ(get_source_names, get_num_source_names, get_source_name_at);

  virtual bool is_stellar(void) const = 0;

  virtual bool has_orbit(void) const = 0;

  virtual bool has_rotation(void) const = 0;

  virtual bool has_frame(void) const = 0;

  virtual bool is_system(void) const;

  double get_bounding_radius(void) const;

  void set_bounding_radius(double bounding_radius);

  virtual double get_position_bounding_radius(void) const = 0;

  virtual LPoint3d get_absolute_reference_point(void) const = 0;

  virtual LPoint3d get_absolute_position(void) const = 0;

  virtual LPoint3d get_local_position(void) const = 0;

  virtual LPoint3d get_frame_position(void) const = 0;

  virtual LQuaterniond get_absolute_orientation(void) const = 0;

  virtual LPoint3d calc_absolute_relative_position(AnchorBase const *anchor) const;

  virtual LPoint3d calc_absolute_relative_position_to(LPoint3d position) const;

  virtual void update(double time, unsigned long int update_id) = 0;

  virtual void update_observer(CameraAnchor &observer, unsigned long int update_id) = 0;

  virtual void update_state(CameraAnchor &observer, unsigned long int update_id) = 0;

  virtual void update_all(double time, CameraAnchor &observer, unsigned long int update_id);

  virtual void update_luminosity(StellarAnchor *star = 0) = 0;

  INLINE double get_apparent_radius(void) const { return get_bounding_radius(); }

  LPoint3d get_cached_absolute_position(void) const { return _global_position; }

  LPoint3d get_cached_local_position(void) const { return _local_position; }

  LQuaterniond get_cached_absolute_orientation(void) {return _orientation; }

  INLINE double get_point_radiance(double distance) const;

  INLINE double get_radiant_flux(void) const;

  bool has_system(void) const;

  SystemAnchor *get_system(void) const;
  void set_system(SystemAnchor * system = nullptr);
  MAKE_PROPERTY(system, get_system, set_system);

  INLINE double get_albedo(void) const;
  INLINE void set_albedo(double albedo);
  MAKE_PROPERTY(_albedo, get_albedo, set_albedo);

  INLINE double get_intrinsic_luminosity(void) const;
  INLINE void set_intrinsic_luminosity(double intrinsic_luminosity);
  MAKE_PROPERTY(_intrinsic_luminosity, get_intrinsic_luminosity, set_intrinsic_luminosity);

  INLINE double get_reflected_luminosity(void) const;
  MAKE_PROPERTY(_reflected_luminosity, get_reflected_luminosity);

  INLINE double get_cached_point_radiance(void) const;
  MAKE_PROPERTY(_point_radiance, get_cached_point_radiance);

public:
  PyObject *ref_object;
  PT(SceneAnchor) _scene_anchor;

PUBLISHED:
  //Flags
  bool visible;
  bool visibility_override;
  bool resolved;
  unsigned long int update_id;
  bool update_frozen;
  bool force_update;

public:
  //Cached values
  LPoint3d _global_position;
  LPoint3d _local_position;

PUBLISHED:
  //TODO: These should have getter and setter
  LPoint3d _position;
  LQuaterniond _orientation;
  double _height_under;

  //Scene parameters
  //TODO: These should have getter
  LPoint3d rel_position;
  double distance_to_obs;
  LVector3d  vector_to_obs;
  double visible_size;
  double z_distance;

protected:
  double bounding_radius;
  // Static properties of the referenced object
  unsigned int object_flags;
  std::string body_class;
  int oid;
  LColor oid_color;
  // Name management data
  ObjectNames object_names;
  std::string description;

  // If this anchor is the primary body of a stellar system, this will point to the system anchor
  PT(SystemAnchor) _system;

  // Helper: build full path name from a pre-computed local name component.
  std::string _build_fullname(const std::string &name, const std::string &separator) const;

public:
  // Temporary
  LColor point_color;
  double _albedo;
  double _intrinsic_luminosity;
  double _reflected_luminosity;
  double _point_radiance;

  MAKE_TYPE("AnchorBase", AnchorTreeBase);
};

#include "anchor.I"

#endif
